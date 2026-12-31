import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from django_email_learning.jobs.job_metrics import track_job_execution
from django_email_learning.jobs.queue_utils import resolve_queue
from django_email_learning.models import (
    JobExecution,
    JobName,
    JobStatus,
    Organization,
    Sendout,
    SendoutDelivery,
    domain_wide_email_enabled,
)
from django_email_learning.ports.task_queue_protocol import TaskQueueProtocol
from django_email_learning.services.email_buttons import link_variables, render_as_text, render_buttons
from django_email_learning.services.email_sender_service import email_sender_service
from django_email_learning.services.learner_language import language_of
from django_email_learning.services.metrics_service import metric_service

logger = logging.getLogger(__name__)

_DEFAULT_FROM_EMAIL = "webmaster@localhost"


def _get_newsletter_from_email(organization: Organization) -> str:
    """Newsletter sendouts share the platform-wide ``DOMAIN_WIDE_EMAIL`` switch
    with course content: when enabled, the newsletter is sent from the
    organization's own address (``<Org Name> <org-slug-id@domain>``). Otherwise
    it falls back to ``NEWSLETTERS.FROM_EMAIL``, then the top-level ``FROM_EMAIL``,
    then ``webmaster@localhost``.
    """
    if domain_wide_email_enabled() and organization.domain_wide_from_email:
        return organization.domain_wide_from_email
    conf: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})
    newsletters_conf: dict = conf.get("NEWSLETTERS", {})
    return newsletters_conf.get("FROM_EMAIL") or conf.get("FROM_EMAIL") or _DEFAULT_FROM_EMAIL


def _get_max_retries() -> int:
    conf: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})
    return int(conf.get("NEWSLETTERS", {}).get("MAX_RETRIES", 3))


class SendNewslettersJob:
    def __init__(self) -> None:
        # Lazy for the same reason as the other jobs: a queue must not claim
        # work before `run()` has confirmed this instance is the one running.
        # `DatabaseSendoutQueue` already defers its own claim, but a queue
        # supplied through SENDOUT_QUEUE need not.
        self._sendout_queue: TaskQueueProtocol[SendoutDelivery] | None = None

    @property
    def sendout_queue(self) -> TaskQueueProtocol[SendoutDelivery]:
        if self._sendout_queue is None:
            self._sendout_queue = self._get_sendout_queue()
        return self._sendout_queue

    @sendout_queue.setter
    def sendout_queue(self, queue: TaskQueueProtocol[SendoutDelivery]) -> None:
        self._sendout_queue = queue

    def start(self) -> JobExecution | None:
        job_execution = JobExecution.start_if_not_running(job_name=JobName.SEND_NEWSLETTERS.value)
        if job_execution is None:
            logger.warning("Another instance of SendNewslettersJob is already running. Exiting this run.")
        return job_execution

    def run(self) -> None:
        job_execution = self.start()
        if job_execution is not None:
            self._run_job(job_execution)

    @track_job_execution(
        metric_service=metric_service,
        job_name=JobName.SEND_NEWSLETTERS.value,
    )
    def _run_job(self, job_execution: JobExecution) -> None:
        while True:
            delivery = self.sendout_queue.next_task()
            if delivery is None:
                job_execution.status = JobStatus.COMPLETED.value
                job_execution.finished_at = timezone.now()
                job_execution.save()
                return
            self.process_delivery(delivery)

    def _get_sendout_queue(self) -> TaskQueueProtocol[SendoutDelivery]:
        from django_email_learning.services.defaults.database_sendout_queue import (
            DatabaseSendoutQueue,
        )

        return resolve_queue("SENDOUT_QUEUE", DatabaseSendoutQueue)

    def process_delivery(self, delivery: SendoutDelivery) -> None:
        try:
            self._send_to_subscriber(
                delivery.sendout,
                delivery.subscriber.email,
                delivery.subscriber.unsubscribe_token,
            )
            delivery.status = SendoutDelivery.Status.SENT
            delivery.sent_at = timezone.now()
            delivery.save()
            logger.info(f"Sendout {delivery.sendout_id}: sent to {delivery.subscriber.email}")
        except Exception:
            logger.exception(f"Sendout {delivery.sendout_id}: failed to send to {delivery.subscriber.email}")
            delivery.retry_count += 1
            max_retries = _get_max_retries()
            if delivery.retry_count >= max_retries:
                delivery.status = SendoutDelivery.Status.FAILED
                logger.error(
                    f"Sendout {delivery.sendout_id}: delivery to {delivery.subscriber.email} "
                    f"permanently failed after {delivery.retry_count} attempts."
                )
            else:
                delivery.status = SendoutDelivery.Status.PENDING
            delivery.save()

        self._maybe_complete_sendout(delivery.sendout)

    def _maybe_complete_sendout(self, sendout: Sendout) -> None:
        """Mark the sendout as SENT once no actionable deliveries remain (best-effort).

        If every delivery permanently failed (zero sent) the sendout is kept as
        SCHEDULED and all failed deliveries are reset to PENDING so the next job
        run retries them — this signals a configuration-level issue rather than
        individual bad addresses.
        """
        max_retries = _get_max_retries()
        still_active = sendout.deliveries.filter(
            status__in=[
                SendoutDelivery.Status.PENDING,
                SendoutDelivery.Status.PROCESSING,
            ]
        ).exists()
        retryable_failures = sendout.deliveries.filter(
            status=SendoutDelivery.Status.FAILED,
            retry_count__lt=max_retries,
        ).exists()

        if still_active or retryable_failures:
            return

        any_sent = sendout.deliveries.filter(status=SendoutDelivery.Status.SENT).exists()
        if any_sent:
            sendout.status = Sendout.Status.SENT
            sendout.sent_at = timezone.now()
            sendout.save()
            logger.info(f"Sendout {sendout.id} marked as sent (best-effort).")
        else:
            logger.error(
                f"Sendout {sendout.id} for newsletter {sendout.newsletter_id}: "
                "all deliveries permanently failed — possible email configuration issue. "
                "Resetting deliveries for retry."
            )
            metric_service.sendout_all_deliveries_failed(
                sendout_id=sendout.id,
                newsletter_id=sendout.newsletter_id,
            )
            sendout.deliveries.filter(status=SendoutDelivery.Status.FAILED).update(
                status=SendoutDelivery.Status.PENDING,
                retry_count=0,
            )
            sendout.scheduled_at = timezone.now() + timedelta(minutes=10)
            sendout.save(update_fields=["scheduled_at"])

    def _send_to_subscriber(self, sendout: Sendout, email: str, unsubscribe_token: object) -> None:
        try:
            unsubscribe_url = reverse(
                "django_email_learning:public:newsletter_unsubscribe",
                kwargs={"token": unsubscribe_token},
            )
            conf: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})
            base_url: str = conf.get("SITE_BASE_URL", "")
            full_unsubscribe_url = f"{base_url.rstrip('/')}{unsubscribe_url}" if base_url else ""
        except Exception:
            full_unsubscribe_url = ""

        # A subscriber has no enrollment, so a button here can only carry their email.
        button_values = link_variables(email=email)
        text_body = render_as_text(sendout.body, button_values)
        context = {
            "subject": sendout.subject,
            "body": render_buttons(sendout.body, button_values, sendout.newsletter.organization.brand_color),
            "content_language": sendout.newsletter.language,
            "newsletter_title": sendout.newsletter.title,
            "unsubscribe_url": full_unsubscribe_url,
            "social_links": sendout.newsletter.organization.social_links.all(),
        }
        headers = (
            {
                "List-Unsubscribe": f"<{full_unsubscribe_url}>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            }
            if full_unsubscribe_url
            else None
        )

        plain_body = text_body
        with language_of(sendout.newsletter):
            if full_unsubscribe_url:
                unsubscribe = _("To unsubscribe, visit: %(url)s") % {"url": full_unsubscribe_url}
                plain_body = f"{text_body}\n\n---\n{unsubscribe}"
            html_body = render_to_string("emails/newsletter_sendout.html", context)

        msg = EmailMultiAlternatives(
            subject=sendout.subject,
            body=plain_body,
            from_email=_get_newsletter_from_email(sendout.newsletter.organization),
            to=[email],
            headers=headers,
        )
        msg.attach_alternative(html_body, "text/html")
        email_sender_service.send(msg)
