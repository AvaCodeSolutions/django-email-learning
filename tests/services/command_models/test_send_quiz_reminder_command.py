import datetime

from django.core import mail
from django.utils import timezone

from django_email_learning.models import ContentDelivery, CourseContent, DeliverySchedule
from django_email_learning.services.command_models.send_quiz_reminder_command import (
    SendQuizReminderCommand,
)


def test_send_quiz_command(db, content_delivery):
    quiz_link = "https://example.com/quiz/token-123"
    test_time = timezone.now() - datetime.timedelta(days=1)
    content_delivery.remind_at = test_time
    delivery_schedule = DeliverySchedule.objects.create(
        delivery=content_delivery,
        link=quiz_link,
    )
    command = SendQuizReminderCommand(
        delivery_schedule=delivery_schedule,
    )

    command.execute()

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.subject == f"Reminder: Quiz '{delivery_schedule.delivery.course_content.quiz.title}' is due soon"
    assert content_delivery.enrollment.learner.email in email.to
    assert quiz_link in email.body
    assert len(email.alternatives) == 1
    delivery_schedule.delivery.refresh_from_db()
    assert delivery_schedule.delivery.reminder_state == ContentDelivery.ReminderStatus.SENT
    assert delivery_schedule.delivery.remind_at is not None
    assert delivery_schedule.delivery.remind_at > test_time


def test_the_reminder_for_an_optional_quiz_does_not_call_it_due(content_delivery, lesson):
    content = content_delivery.course_content
    content.quiz.is_blocking = False
    content.quiz.save()
    CourseContent.objects.create(
        course=content.course,
        priority=content.priority + 1,
        type="lesson",
        lesson=lesson,
        waiting_period=60,
        is_published=True,
    )
    schedule = DeliverySchedule.objects.create(delivery=content_delivery, link="https://example.com/quiz")

    SendQuizReminderCommand(delivery_schedule=schedule).execute()

    email = mail.outbox[0]
    assert email.subject == f"Reminder: Quiz '{content.quiz.title}' is waiting for you"
    for body in (email.body, email.alternatives[0][0]):
        text = " ".join(body.split())
        assert "This quiz is optional, and you can take it at any time." in text
        assert f"your course continues after {content_delivery.valid_until:%Y-%m-%d}" in text
        assert "valid until" not in text
