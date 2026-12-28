import pytest
from django.core import mail

from django_email_learning.models import CourseContent
from django_email_learning.services.command_models.send_quiz_command import (
    SendQuizCommand,
)


def test_send_quiz_command(db, course_quiz_content):
    quiz_link = "https://example.com/quiz/token-123"
    command = SendQuizCommand(
        command_name="send_quiz",
        content_id=course_quiz_content.id,
        email="test@example.com",
        link=quiz_link,
    )

    command.execute()

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.subject == course_quiz_content.quiz.title
    assert "test@example.com" in email.to
    assert quiz_link in email.body
    assert len(email.alternatives) == 1
    assert email.alternatives[0][1] == "text/html"


def test_send_quiz_command_with_amp_enabled(db, course_quiz_content, settings):
    settings.DJANGO_EMAIL_LEARNING["AMP_ENABLED"] = True
    quiz_link = "https://example.com/quiz/token-123"
    command = SendQuizCommand(
        command_name="send_quiz",
        content_id=course_quiz_content.id,
        email="test@example.com",
        link=quiz_link,
    )

    command.execute()

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.subject == course_quiz_content.quiz.title
    assert "test@example.com" in email.to
    assert quiz_link in email.body
    assert len(email.alternatives) == 2
    assert email.alternatives[0][1] == "text/html"
    assert email.alternatives[1][1] == "text/x-amp-html"


def _send(content):
    SendQuizCommand(content_id=content.id, email="test@example.com", link="https://example.com/quiz").execute()
    email = mail.outbox[0]
    return [" ".join(body.split()) for body in (email.body, email.alternatives[0][0])]


def _add_next_lesson(content, lesson):
    CourseContent.objects.create(
        course=content.course,
        priority=content.priority + 1,
        type="lesson",
        lesson=lesson,
        waiting_period=60,
        is_published=True,
    )


@pytest.mark.parametrize(
    "deadline_days,expected",
    [
        (14, "Your course continues after you answer, or after 14 days if you do not."),
        (1, "Your course continues after you answer, or after 1 day if you do not."),
        (0, "Your course continues after you answer."),
    ],
)
def test_an_optional_quiz_says_when_the_course_continues(course_quiz_content, lesson, deadline_days, expected):
    quiz = course_quiz_content.quiz
    quiz.is_blocking = False
    quiz.deadline_days = deadline_days
    quiz.save()
    _add_next_lesson(course_quiz_content, lesson)

    for body in _send(course_quiz_content):
        assert "This quiz is optional, and you can take it at any time." in body
        assert expected in body
        assert "submit your responses" not in body


def test_an_optional_quiz_at_the_end_does_not_promise_more_content(course_quiz_content):
    course_quiz_content.quiz.is_blocking = False
    course_quiz_content.quiz.save()

    for body in _send(course_quiz_content):
        assert "This quiz is optional" in body
        assert "Your course continues" not in body


def test_a_blocking_quiz_states_its_deadline(course_quiz_content):
    course_quiz_content.quiz.is_blocking = True
    course_quiz_content.quiz.save()

    for body in _send(course_quiz_content):
        assert "14 days" in body
        assert "optional" not in body
