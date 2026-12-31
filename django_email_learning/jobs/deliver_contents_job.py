import datetime
import logging
from concurrent.futures import Future, ThreadPoolExecutor, as_completed

from django.conf import settings
from django.db import close_old_connections
from django.db.models import Q
from django.utils import timezone

from django_email_learning.jobs.job_metrics import track_job_execution
from django_email_learning.jobs.queue_utils import resolve_queue
from django_email_learning.models import (
    CourseContentType,
    DeliverySchedule,
    DeliveryStatus,
    JobExecution,
    JobName,
    JobStatus,
)
from django_email_learning.ports.task_queue_protocol import TaskQueueProtocol
from django_email_learning.services import gate_service
from django_email_learning.services.command_models.send_assignment_command import (
    AssignmentNotFoundError,
    SendAssignmentCommand,
)
from django_email_learning.services.command_models.send_decision_command import (
    DecisionNotFoundError,
    SendDecisionCommand,
)
from django_email_learning.services.command_models.send_gate_command import GateNotFoundError
from django_email_learning.services.command_models.send_lesson_command import (
    LessonNotFoundError,
    SendLessonCommand,
)
from django_email_learning.services.command_models.send_quiz_command import (
    QuizNotFoundError,
    SendQuizCommand,
)
from django_email_learning.services.metrics_service import metric_service

logger = logging.getLogger(__name__)


def _get_delivery_workers() -> int:
    """Return the configured number of delivery worker threads (default 1)."""
    return int(getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("DELIVERY_WORKERS", 1))


def _get_stale_claim_hours() -> int:
    """Hours after which a PROCESSING schedule is considered abandoned (default 2)."""
    return int(getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("STALE_CLAIM_HOURS", 2))


class DeliverContentsJob:
    def __init__(self, delivery_queue: TaskQueueProtocol[DeliverySchedule] | None = None) -> None:
        # A caller that only needs `process_delivery` for a schedule it has
        # already claimed can pass its own queue, so constructing the job does
        # not claim a batch of work the running job should be handling.
        #
        # Resolution is lazy: building the default queue reaches the database,
        # and `run()` may exit without processing anything when another
        # instance holds the run lock. Anything claimed before that point would
        # never be released.
        self._delivery_queue = delivery_queue

    @property
    def delivery_queue(self) -> TaskQueueProtocol[DeliverySchedule]:
        if self._delivery_queue is None:
            self._delivery_queue = self.get_delivery_queue()
        return self._delivery_queue

    @delivery_queue.setter
    def delivery_queue(self, queue: TaskQueueProtocol[DeliverySchedule]) -> None:
        self._delivery_queue = queue

    def start(self) -> JobExecution | None:
        job_execution = JobExecution.start_if_not_running(job_name=JobName.DELIVER_CONTENTS.value)
        if job_execution is None:
            logger.warning("Another instance of DeliverContentsJob is already running. Exiting this run.")
        return job_execution

    def run(self) -> None:
        job_execution = self.start()
        if job_execution is not None:
            self._run_job(job_execution)

    @track_job_execution(
        metric_service=metric_service,
        job_name=JobName.DELIVER_CONTENTS.value,
    )
    def _run_job(self, job_execution: JobExecution) -> None:
        self.requeue_stale_claims()
        workers = _get_delivery_workers()

        if workers <= 1:
            self._run_sequential(job_execution)
        else:
            logger.info(f"Starting delivery job with {workers} worker threads.")
            self._run_threaded(job_execution, workers)

    # ── sequential (original behaviour, workers=1) ──────────────────────────

    def _run_sequential(self, job_execution: JobExecution) -> None:
        while True:
            delivery_schedule = self.delivery_queue.next_task()
            if delivery_schedule is None:
                job_execution.status = JobStatus.COMPLETED.value
                job_execution.finished_at = timezone.now()
                job_execution.save()
                return
            try:
                self.process_delivery(delivery_schedule)
            except Exception as e:
                self.block_delivery(delivery_schedule, e)

    # ── threaded (workers > 1) ───────────────────────────────────────────────

    def _run_threaded(self, job_execution: JobExecution, workers: int) -> None:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures: dict[Future[None], DeliverySchedule] = {}
            exhausted = False

            while not exhausted or futures:
                # Submit new tasks while there is capacity and the queue is not empty
                while not exhausted and len(futures) < workers:
                    delivery_schedule = self.delivery_queue.next_task()
                    if delivery_schedule is None:
                        exhausted = True
                        break
                    future = executor.submit(self._worker, delivery_schedule)
                    futures[future] = delivery_schedule

                # Collect completed futures
                done = {f for f in futures if f.done()}
                for future in done:
                    delivery_schedule = futures.pop(future)
                    try:
                        future.result()
                    except Exception as e:
                        self.block_delivery(delivery_schedule, e)

                # Avoid a tight spin-wait when all workers are busy
                if not done and futures:
                    next(as_completed(futures), None)

        job_execution.status = JobStatus.COMPLETED.value
        job_execution.finished_at = timezone.now()
        job_execution.save()

    def _worker(self, delivery_schedule: DeliverySchedule) -> None:
        """Entry point for each worker thread."""
        # Each thread needs its own DB connection.
        close_old_connections()
        try:
            self.process_delivery(delivery_schedule)
        except Exception as e:
            self.block_delivery(delivery_schedule, e)
            raise
        finally:
            # Release it when the delivery ends, not when this thread next picks
            # one up: an idle worker otherwise holds a pooled connection that the
            # other workers and the job's own thread are waiting on.
            close_old_connections()

    def requeue_stale_claims(self) -> int:
        """Return schedules whose claim was never completed to the queue.

        A schedule is moved to PROCESSING before it is sent, and moved out of it
        by whatever happens next - delivered, canceled, rescheduled, blocked. A
        worker that dies in between (SIGKILL on deploy, OOM, a request killed by
        the gunicorn timeout) never runs that second step, and because the queue
        only ever looks for SCHEDULED rows the claim is invisible from then on.

        Only claims older than `STALE_CLAIM_HOURS` are touched, so a delivery
        that is genuinely in flight - including one being sent by hand from the
        learners page - is never pulled out from under the worker sending it.
        Rows claimed before `claimed_at` existed are always stale: nothing is
        writing them any more.
        """
        cutoff = timezone.now() - datetime.timedelta(hours=_get_stale_claim_hours())
        stale_ids = list(
            DeliverySchedule.objects.filter(status=DeliveryStatus.PROCESSING)
            .filter(Q(claimed_at__lt=cutoff) | Q(claimed_at__isnull=True))
            .values_list("id", flat=True)
        )
        if not stale_ids:
            return 0

        DeliverySchedule.objects.filter(id__in=stale_ids).update(
            status=DeliveryStatus.SCHEDULED,
            time=timezone.now(),
            claimed_at=None,
        )
        logger.warning(
            f"Requeued {len(stale_ids)} delivery schedule(s) abandoned in {DeliveryStatus.PROCESSING}: {stale_ids}"
        )
        return len(stale_ids)

    def block_delivery(self, delivery_schedule: DeliverySchedule, exc: Exception) -> None:
        """Mark a delivery as BLOCKED and emit a metric."""
        delivery_schedule.status = DeliveryStatus.BLOCKED
        delivery_schedule.save()
        metric_service.delivery_schedule_blocked(delivery_schedule.delivery.course_content.id)
        logger.exception(f"Error processing delivery schedule {delivery_schedule.id}: {exc}. Marking as BLOCKED.")

    # ── queue / delivery logic (unchanged) ──────────────────────────────────

    def get_delivery_queue(self) -> TaskQueueProtocol[DeliverySchedule]:
        from django_email_learning.services.defaults.database_delivery_queue import (
            DatabaseDeliveryQueue,
        )

        return resolve_queue("DELIVERY_QUEUE", DatabaseDeliveryQueue)

    def process_delivery(self, delivery_schedule: DeliverySchedule) -> None:
        course_content = delivery_schedule.delivery.course_content
        if not course_content.is_published:
            enrollment_id = delivery_schedule.delivery.enrollment.id
            logger.warning(
                f"CourseContent {course_content.id} is not published. Canceling the delivery "
                f"and advancing enrollment {enrollment_id} to the next content."
            )
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            # Unpublishing content mid-course used to strand the learner here: the
            # schedule was canceled but nothing scheduled what comes next, so the
            # enrollment never progressed. Skip over the unpublished content the
            # same way a delivered lesson would.
            next_delivery = delivery_schedule.delivery.schedule_next_delivery()
            if next_delivery:
                logger.info(f"Scheduled next delivery {next_delivery.id} for enrollment {enrollment_id}")
            else:
                logger.info(f"No more content to schedule for enrollment {enrollment_id}. Graduating.")
                delivery_schedule.delivery.enrollment.graduate()
            return

        if course_content.type in (CourseContentType.QUIZ, CourseContentType.ASSIGNMENT, CourseContentType.DECISION):
            # Before sending, so that it cannot overwrite what a quick answer changes.
            delivery_schedule.delivery.restart_deadline()

        if course_content.type == CourseContentType.LESSON:
            is_delivered = self.send_lesson_content(delivery_schedule)
            if is_delivered:
                logger.info(
                    f"Lesson content delivered for DeliverySchedule ID {delivery_schedule.id}. Scheduling next content."
                )
                next_delivery = delivery_schedule.delivery.schedule_next_delivery()
                enrollment_id = delivery_schedule.delivery.enrollment.id
                if next_delivery:
                    logger.info(f"Scheduled next delivery {next_delivery.id} for enrollment {enrollment_id}")
                else:
                    logger.info(f"No more content to schedule for enrollment {enrollment_id}")
                    delivery_schedule.delivery.enrollment.graduate()

        elif course_content.type == CourseContentType.QUIZ:
            is_delivered = self.send_quiz_content(delivery_schedule)

            # For quiz we don't schedule next content automatically,
            # because the scheduling should be done after quiz completion.
            if is_delivered:
                logger.info(
                    f"Quiz content delivered for DeliverySchedule ID {delivery_schedule.id}. "
                    "Next content scheduling is deferred until quiz completion."
                )
        elif course_content.type == CourseContentType.DECISION:
            is_delivered = self.send_decision_content(delivery_schedule)
            # Like a quiz, the next content waits for the learner's answer, which picks the route.
            if is_delivered:
                logger.info(
                    f"Decision content delivered for DeliverySchedule ID {delivery_schedule.id}. "
                    "Next content scheduling is deferred until the learner answers."
                )
        elif course_content.type == CourseContentType.GATE:
            # The learner either walks through an unlocked gate or waits there; either way
            # what comes next is scheduled by the gate service, not here.
            self.send_gate_content(delivery_schedule)
        elif course_content.type == CourseContentType.ASSIGNMENT and course_content.assignment is not None:
            is_delivered = self.send_assignment_content(delivery_schedule)

            # For assignment we don't schedule next content automatically,
            # because the scheduling should be done after assignment completion.
            if is_delivered:
                if not course_content.assignment.is_blocking:
                    logger.info(
                        f"Non-blocking assignment content "
                        f"delivered for DeliverySchedule ID {delivery_schedule.id}. Scheduling next content."
                    )
                    next_delivery = delivery_schedule.delivery.schedule_next_delivery()
                    enrollment_id = delivery_schedule.delivery.enrollment.id
                    if next_delivery:
                        logger.info(f"Scheduled next delivery {next_delivery.id} for enrollment {enrollment_id}")
                    else:
                        logger.info(f"No more content to schedule for enrollment {enrollment_id}")
                        delivery_schedule.delivery.enrollment.graduate()
        else:
            # No branch above matched, so nothing was sent and nothing changed
            # the status. Leaving the schedule in PROCESSING would hide it from
            # the queue for good, so fail it loudly instead.
            logger.error(
                f"CourseContent {course_content.id} has type '{course_content.type}' with no content to send. "
                f"Blocking DeliverySchedule ID {delivery_schedule.id}."
            )
            delivery_schedule.status = DeliveryStatus.BLOCKED
            delivery_schedule.save()
            metric_service.delivery_schedule_blocked(course_content.id)

    def send_lesson_content(self, delivery_schedule: DeliverySchedule) -> bool:
        if not delivery_schedule.delivery.course_content.lesson:
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            logger.error(
                f"DeliverySchedule ID {delivery_schedule.id} has no associated lesson. Canceling the delivery."
            )
            return False

        try:
            command = SendLessonCommand(
                content_id=delivery_schedule.delivery.course_content.id,
                email=delivery_schedule.delivery.enrollment.learner.email,
            )
            command.execute()
            delivery_schedule.status = DeliveryStatus.DELIVERED
            delivery_schedule.save()
            return True

        except LessonNotFoundError:
            logger.error(
                f"Lesson with ID {delivery_schedule.delivery.course_content.lesson.id} not found. "
                f"Canceling the delivery."
            )
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
        except Exception as e:
            logger.exception(f"Failed to send lesson content for DeliverySchedule ID {delivery_schedule.id}: {str(e)}")
            self.handle_failed_delivery(delivery_schedule)
        return False

    def send_quiz_content(self, delivery_schedule: DeliverySchedule) -> bool:
        if not delivery_schedule.delivery.course_content.quiz:
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            logger.error(f"DeliverySchedule ID {delivery_schedule.id} has no associated quiz. Canceling the delivery.")
            return False

        try:
            if not delivery_schedule.link:
                link = delivery_schedule.generate_link()
                delivery_schedule.link = link
                delivery_schedule.save()

            command = SendQuizCommand(
                content_id=delivery_schedule.delivery.course_content.id,
                email=delivery_schedule.delivery.enrollment.learner.email,
                link=delivery_schedule.link,
            )
            command.execute()
            delivery_schedule.status = DeliveryStatus.DELIVERED
            delivery_schedule.save()

            return True
        except QuizNotFoundError:
            logger.error(
                f"Quiz with ID {delivery_schedule.delivery.course_content.quiz.id} not found. Canceling the delivery."
            )
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
        except Exception as e:
            logger.exception(f"Failed to send quiz content for DeliverySchedule ID {delivery_schedule.id}: {str(e)}")
            self.handle_failed_delivery(delivery_schedule)
        return False

    def send_decision_content(self, delivery_schedule: DeliverySchedule) -> bool:
        if not delivery_schedule.delivery.course_content.decision:
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            logger.error(
                f"DeliverySchedule ID {delivery_schedule.id} has no associated decision. Canceling the delivery."
            )
            return False

        try:
            if not delivery_schedule.link:
                delivery_schedule.link = delivery_schedule.generate_link()
                delivery_schedule.save()
            SendDecisionCommand(
                content_id=delivery_schedule.delivery.course_content.id,
                email=delivery_schedule.delivery.enrollment.learner.email,
                link=delivery_schedule.link,
            ).execute()
            delivery_schedule.status = DeliveryStatus.DELIVERED
            delivery_schedule.save()
            return True
        except DecisionNotFoundError:
            logger.error(f"Decision for DeliverySchedule ID {delivery_schedule.id} not found. Canceling the delivery.")
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
        except Exception as e:
            logger.exception(
                f"Failed to send decision content for DeliverySchedule ID {delivery_schedule.id}: {str(e)}"
            )
            self.handle_failed_delivery(delivery_schedule)
        return False

    def send_gate_content(self, delivery_schedule: DeliverySchedule) -> bool:
        if not delivery_schedule.delivery.course_content.gate:
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            logger.error(f"DeliverySchedule ID {delivery_schedule.id} has no associated gate. Canceling the delivery.")
            return False

        try:
            gate_service.reach_gate(delivery_schedule)
            return True
        except GateNotFoundError:
            logger.error(f"Gate for DeliverySchedule ID {delivery_schedule.id} not found. Canceling the delivery.")
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
        except Exception as e:
            logger.exception(f"Failed to deliver gate for DeliverySchedule ID {delivery_schedule.id}: {str(e)}")
            self.handle_failed_delivery(delivery_schedule)
        return False

    def send_assignment_content(self, delivery_schedule: DeliverySchedule) -> bool:
        if not delivery_schedule.delivery.course_content.assignment:
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
            logger.error(
                f"DeliverySchedule ID {delivery_schedule.id} has no associated assignment. Canceling the delivery."
            )
            return False

        try:
            if not delivery_schedule.link:
                link = delivery_schedule.generate_link()
                delivery_schedule.link = link
                delivery_schedule.save()

            command = SendAssignmentCommand(
                content_id=delivery_schedule.delivery.course_content.id,
                email=delivery_schedule.delivery.enrollment.learner.email,
                link=delivery_schedule.link,
            )
            command.execute()
            delivery_schedule.status = DeliveryStatus.DELIVERED
            delivery_schedule.save()

            return True
        except AssignmentNotFoundError:
            logger.error(
                f"Assignment with ID {delivery_schedule.delivery.course_content.assignment.id} not found. "
                f"Canceling the delivery."
            )
            delivery_schedule.status = DeliveryStatus.CANCELED
            delivery_schedule.save()
        except Exception as e:
            logger.exception(
                f"Failed to send assignment content for DeliverySchedule ID {delivery_schedule.id}: {str(e)}"
            )
            self.handle_failed_delivery(delivery_schedule)
        return False

    def handle_failed_delivery(self, delivery_schedule: DeliverySchedule) -> None:
        # TODO: Add metric logging for rescheduled failed attempts.
        """Handle a failed delivery by rescheduling or blocking it."""
        if delivery_schedule.failed_attempts >= 3:
            logger.error(
                f"DeliverySchedule ID {delivery_schedule.id} has reached maximum retry attempts. Blocking the delivery."
            )
            delivery_schedule.status = DeliveryStatus.BLOCKED
            delivery_schedule.save()
            metric_service.delivery_schedule_blocked(delivery_schedule.delivery.course_content.id)
        else:
            delivery_schedule.time += datetime.timedelta(minutes=60)
            delivery_schedule.failed_attempts += 1
            delivery_schedule.status = DeliveryStatus.SCHEDULED
            delivery_schedule.claimed_at = None
            delivery_schedule.save()
