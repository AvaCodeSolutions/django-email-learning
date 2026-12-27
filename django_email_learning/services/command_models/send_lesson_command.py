from typing import Literal, Optional

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

from django_email_learning.models import (
    CourseContent,
    Enrollment,
    EnrollmentStatus,
)
from django_email_learning.services.command_models.abstract_command import (
    AbstractCommand,
)
from django_email_learning.services.email_buttons import link_variables, render_as_text, render_buttons
from django_email_learning.services.email_sender_service import email_sender_service
from django_email_learning.services.learner_language import language_of
from django_email_learning.services.metrics_service import MetricsService
from django_email_learning.services.utils import mask_email


class LessonNotFoundError(Exception):
    pass


class SendLessonCommand(AbstractCommand):
    command_name: Literal["send_lesson"] = "send_lesson"
    content_id: int
    email: str

    def execute(self) -> None:
        metric_service = MetricsService()
        content = CourseContent.objects.get(id=self.content_id)
        if not content.lesson:
            raise LessonNotFoundError(f"CourseContent with ID {self.content_id} has no associated lesson")
        self.logger.info(f"Sending lesson with ID {content.lesson.id} to email {mask_email(self.email)}")

        lesson = content.lesson

        subject = lesson.title
        enrollment = Enrollment.objects.filter(
            course=content.course,
            learner__email=self.email,
            status=EnrollmentStatus.ACTIVE,
        ).first()
        # None on a branching course, where the template renders no bar rather than a
        # percentage of a path not every learner walks.
        progress: Optional[int]
        if not enrollment:
            progress = 0
        else:
            progress = enrollment.learner_progress_percentage(extra_delivered=1)
        next_content = content.get_next()
        # A gate the learner already holds an unlock for is walked straight through, so
        # telling them it is pending would be wrong - what follows it is their next email.
        while (
            enrollment
            and next_content
            and next_content.gate
            and enrollment.gate_unlocks.filter(course_content=next_content).exists()
        ):
            next_content = next_content.get_next()

        conf = settings.DJANGO_EMAIL_LEARNING
        delivery = enrollment.content_deliveries.filter(course_content=content).first() if enrollment else None
        track_open_url = (
            f"{conf['SITE_BASE_URL']}"
            f"{reverse('django_email_learning:personalised:track_open', kwargs={'hash_value': delivery.hash_value})}"
            if delivery
            else None
        )

        button_values = link_variables(enrollment_id=enrollment.id if enrollment else None, email=self.email)
        with language_of(content.course):
            context = {
                "lesson": lesson,
                "lesson_content": render_buttons(
                    lesson.content, button_values, content.course.organization.brand_color
                ),
                "lesson_text": render_as_text(lesson.content, button_values),
                "unsubscribe_link": content.course.generate_unsubscribe_link(self.email),
                "progress": progress,
                "next_content": next_content,
                "course_slug": content.course.slug,
                "support_imap_interface": content.course.imap_connection is not None,
                "imap_email_address": content.course.imap_connection.email if content.course.imap_connection else None,
                "track_open_url": track_open_url,
                **email_sender_service.organization_footer_context(content.course),
            }
            payload = render_to_string("emails/lesson.txt", context)

            email_message = EmailMultiAlternatives(
                subject=subject,
                body=payload,
                from_email=email_sender_service.from_email_for_course(content.course),
                to=[self.email],
            )
            email_message.attach_alternative(render_to_string("emails/lesson.html", context), "text/html")

        email_sender_service.send(email_message)
        metric_service.lesson_sent(
            course_slug=content.course.slug,
            organization_id=content.course.organization.id,
            lesson_id=lesson.id,
        )
