import logging

from django.core.mail import EmailMultiAlternatives
from django.db.models import Exists, OuterRef
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.translation import gettext as _

from django_email_learning.jobs.job_metrics import track_job_execution
from django_email_learning.models import (
    ContentDelivery,
    CourseContentType,
    DeactivationReason,
    DeliverySchedule,
    DeliveryStatus,
    EnrollmentStatus,
    JobExecution,
    JobName,
    JobStatus,
)
from django_email_learning.services import gate_service
from django_email_learning.services.email_sender_service import email_sender_service
from django_email_learning.services.learner_language import language_of
from django_email_learning.services.metrics_service import metric_service
from django_email_learning.services.utils import mask_email

logger = logging.getLogger(__name__)


class DeactivateInactiveEnrollmentsJob:
    def start(self) -> JobExecution | None:
        job_execution = JobExecution.start_if_not_running(job_name=JobName.DEACTIVATE_ENROLLMENTS.value)
        if job_execution is None:
            logger.warning("Another instance of DEACTIVATE_ENROLLMENTS is already running. Exiting this run.")
        return job_execution

    def run(self) -> None:
        job_execution = self.start()
        if job_execution is not None:
            self._run_job(job_execution)

    @track_job_execution(
        metric_service=metric_service,
        job_name=JobName.DEACTIVATE_ENROLLMENTS.value,
    )
    def _run_job(self, job_execution: JobExecution) -> None:
        deliveries = ContentDelivery.objects.filter(
            valid_until__lt=timezone.now(),
            enrollment__status=EnrollmentStatus.ACTIVE,
        ).exclude(
            # Not sent yet, so its deadline has not started.
            Exists(
                DeliverySchedule.objects.filter(
                    delivery=OuterRef("pk"),
                    status__in=[DeliveryStatus.SCHEDULED, DeliveryStatus.PROCESSING],
                )
            )
        )

        for delivery in deliveries:
            if delivery.course_content.lesson:
                continue

            if delivery.course_content.gate:
                # A gate's timeout has its own outcome and its own email.
                gate_service.expire_gate(delivery)
                continue

            if delivery.has_moved_on():
                # Nothing is waiting for this answer any more.
                delivery.valid_until = None
                delivery.save()
                continue

            if not delivery.course_content.is_blocking:
                # If the quiz is non-blocking, we do not want to deactivate the enrollment.
                # Instead, we simply skip to the next delivery.
                logger.info(
                    f"Skipping deactivation for enrollment {delivery.enrollment.id} because \
                    {delivery.course_content.title} is non-blocking."
                )
                delivery.schedule_next_delivery()
                delivery.valid_until = None  # Clear the valid_until since we've scheduled the next delivery
                delivery.save()
                continue

            enrollment = delivery.enrollment
            enrollment.status = EnrollmentStatus.DEACTIVATED
            enrollment.deactivation_reason = DeactivationReason.INACTIVE
            enrollment.save()

            course_title = delivery.course_content.course.title
            logger.info(
                f"Deactivated enrollment {enrollment.id} for learner {mask_email(enrollment.learner.email)} due to \
                missed deadline for assignment {delivery.course_content.title} in course {course_title}."
            )

            self.send_deactivation_email(
                enrollment.learner.email,
                delivery,
                course_title,
                delivery.course_content.course.organization.name,
            )
            metric_service.user_enrollment_deactivated(
                course_slug=delivery.course_content.course.slug,
                organization_id=delivery.course_content.course.organization.id,
                reason=DeactivationReason.INACTIVE.value,
            )

        job_execution.status = JobStatus.COMPLETED.value
        job_execution.finished_at = timezone.now()
        job_execution.save()

    def send_deactivation_email(
        self,
        email: str,
        delivery: ContentDelivery,
        course_title: str,
        organization_name: str,
    ) -> None:
        with language_of(delivery.course_content.course):
            subject = _("Your deadline has passed — enrollment deactivated")
            # Lessons and gates never end an enrollment this way.
            content_type = {
                CourseContentType.QUIZ: _("quiz"),
                CourseContentType.ASSIGNMENT: _("assignment"),
                CourseContentType.DECISION: _("decision"),
            }.get(CourseContentType(delivery.course_content.type), delivery.course_content.type)
            context = {
                "content_title": f"{content_type} {delivery.course_content.title}",
                "course_title": course_title,
                "organization_name": organization_name,
                **email_sender_service.organization_footer_context(delivery.course_content.course),
            }
            body = render_to_string(
                "emails/deactivation_deadline_passed.txt",
                context,
            )
            email_message = EmailMultiAlternatives(
                subject=subject,
                body=body,
                from_email=email_sender_service.from_email_for_course(delivery.course_content.course),
                to=[email],
            )
            email_message.attach_alternative(
                render_to_string("emails/deactivation_deadline_passed.html", context),
                "text/html",
            )

        email_sender_service.send(email_message)
