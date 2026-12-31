"""Learners are written to, and answered, in the language of the course or newsletter.

The library ships no catalogs, so these tests bring the ones of an imaginary project.
"""

import json
import re
import struct
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone, translation

import django_email_learning
from django_email_learning.jobs.deactivate_inactive_enrollments_job import DeactivateInactiveEnrollmentsJob
from django_email_learning.jobs.send_newsletters_job import SendNewslettersJob
from django_email_learning.models import (
    Assignment,
    AssignmentSubmission,
    Certificate,
    ContentDelivery,
    CourseContent,
    DecisionPoint,
    DeliverySchedule,
    DeliveryStatus,
    EnrollmentStatus,
    Gate,
    Lesson,
    Newsletter,
    NewsletterSubscriber,
    Quiz,
    Sendout,
)
from django_email_learning.public.api.views import _send_newsletter_confirmation_email
from django_email_learning.services import enrollment_emails, gate_service, jwt_service
from django_email_learning.services.command_models.enroll_command import EnrollCommand
from django_email_learning.services.command_models.send_assignment_command import SendAssignmentCommand
from django_email_learning.services.command_models.send_assignment_reminder_command import (
    SendAssignmentReminderCommand,
)
from django_email_learning.services.command_models.send_assignment_review_command import SendAssignmentReviewCommand
from django_email_learning.services.command_models.send_decision_command import SendDecisionCommand
from django_email_learning.services.command_models.send_decision_reminder_command import SendDecisionReminderCommand
from django_email_learning.services.command_models.send_gate_command import SendGateCommand, SendGateUnlockedCommand
from django_email_learning.services.command_models.send_lesson_command import SendLessonCommand
from django_email_learning.services.command_models.send_quiz_command import SendQuizCommand
from django_email_learning.services.command_models.send_quiz_reminder_command import SendQuizReminderCommand
from django_email_learning.services.learner_language import SAMPLES, language_of

# Every one of these is marked with the language, so a test sees which one was used.
TRANSLATED = [
    *SAMPLES,
    "Are you sure you want to unsubscribe from our mailing list?",
    "Certificate of Completion",
    "Error",
    "Hello there,",
    "Reminder: Assignment '{assignment_title}' is due soon",
    "Reminder: Quiz '{quiz_title}' is due soon",
    "Reminder: verify your enrollment in %(course_title)s",
    "Reminder: {decision_title}",
    "Submit",
    "Subscription confirmed",
    "The link has expired.",
    "The quiz link has already been used and is not valid anymore.",
    "To unsubscribe, visit: %(url)s",
    "Token is expired",
    "You have failed the quiz with score {score}. Please review the material and try again.",
    "You've been unsubscribed",
    "Your assignment has been approved",
    "Your deadline has passed — enrollment deactivated",
    "Your enrollment in %(course_title)s has ended",
    "Your enrollment in %(course_title)s is still waiting",
    "quiz",
]


def _write_catalog(directory: Path, language: str) -> None:
    """A compiled catalog (.mo), written here so the tests need no gettext tools."""
    messages = {"": "Content-Type: text/plain; charset=UTF-8\n"}
    messages |= {text: f"[{language}] {text}" for text in TRANSLATED}
    ids = sorted(messages, key=str.encode)
    texts = [text.encode() for text in [*ids, *(messages[id] for id in ids)]]
    offset = 28 + 8 * len(texts)
    table = b""
    for text in texts:
        table += struct.pack("<II", len(text), offset)
        offset += len(text) + 1
    header = struct.pack("<7I", 0x950412DE, 0, len(ids), 28, 28 + 8 * len(ids), 0, 0)
    path = directory / language / "LC_MESSAGES" / "django.mo"
    path.parent.mkdir(parents=True)
    path.write_bytes(header + table + b"".join(text + b"\0" for text in texts))


@pytest.fixture
def catalogs(tmp_path, settings):
    for language in ("ar", "de"):
        _write_catalog(tmp_path, language)
    settings.LOCALE_PATHS = [tmp_path]


@pytest.fixture(params=[("de", "ltr"), ("ar", "rtl")], ids=["de", "ar"])
def language(request, catalogs, course):
    course.language, direction = request.param
    course.save()
    return course.language, direction


def _set_language(course, language):
    course.language = language
    course.save()


def _delivery(enrollment, **content):
    course_content = CourseContent.objects.create(
        course=enrollment.course, priority=9, waiting_period=3600, is_published=True, **content
    )
    delivery = ContentDelivery.objects.create(enrollment=enrollment, course_content=course_content)
    schedule = DeliverySchedule.objects.create(delivery=delivery, link="https://example.com/?token=abc")
    return course_content, delivery, schedule


def _send_lesson(enrollment):
    content, *_ = _delivery(enrollment, type="lesson", lesson=Lesson.objects.create(title="One", content="<p>1</p>"))
    SendLessonCommand(content_id=content.id, email=enrollment.learner.email).execute()


def _quiz(enrollment):
    quiz = Quiz.objects.create(title="Quiz", required_score=50, deadline_days=3, selection_strategy="all")
    return _delivery(enrollment, type="quiz", quiz=quiz)


def _send_quiz(enrollment):
    content, *_ = _quiz(enrollment)
    SendQuizCommand(content_id=content.id, email=enrollment.learner.email, link="https://example.com/").execute()


def _send_quiz_reminder(enrollment):
    SendQuizReminderCommand(delivery_schedule=_quiz(enrollment)[2]).execute()


def _assignment(enrollment):
    assignment = Assignment.objects.create(
        title="Essay",
        description="Write",
        deadline_days=3,
        requires_text_submission=True,
        requires_file_submission=False,
    )
    return _delivery(enrollment, type="assignment", assignment=assignment)


def _send_assignment(enrollment):
    content, *_ = _assignment(enrollment)
    SendAssignmentCommand(content_id=content.id, email=enrollment.learner.email, link="https://example.com/").execute()


def _send_assignment_reminder(enrollment):
    SendAssignmentReminderCommand(delivery_schedule=_assignment(enrollment)[2]).execute()


def _send_assignment_review(enrollment):
    submission = AssignmentSubmission.objects.create(delivery=_assignment(enrollment)[1], text_submission="Text")
    submission.status = AssignmentSubmission.SubmissionStatus.APPROVED
    SendAssignmentReviewCommand(submission=submission).execute()


def _decision(enrollment):
    return _delivery(
        enrollment, type="decision", decision=DecisionPoint.objects.create(title="Which?", prompt="Which?")
    )


def _send_decision(enrollment):
    content, *_ = _decision(enrollment)
    link = "https://example.com/?token=abc"
    SendDecisionCommand(content_id=content.id, email=enrollment.learner.email, link=link).execute()


def _send_decision_reminder(enrollment):
    SendDecisionReminderCommand(delivery_schedule=_decision(enrollment)[2]).execute()


def _gate(enrollment):
    gate = Gate.objects.create(title="Pay", key="pay", message="<p>Pay</p>", unlocked_message="<p>Paid</p>")
    return _delivery(enrollment, type="gate", gate=gate)


def _send_gate(enrollment):
    content, *_ = _gate(enrollment)
    SendGateCommand(content_id=content.id, enrollment_id=enrollment.id, email=enrollment.learner.email).execute()


def _send_gate_unlocked(enrollment):
    content, *_ = _gate(enrollment)
    SendGateUnlockedCommand(
        content_id=content.id, enrollment_id=enrollment.id, email=enrollment.learner.email
    ).execute()


def _send_gate_expired(enrollment):
    gate_service.expire_gate(_gate(enrollment)[1])


def _send_deactivation(enrollment):
    _content, delivery, schedule = _quiz(enrollment)
    schedule.status = DeliveryStatus.DELIVERED
    schedule.save()
    ContentDelivery.objects.filter(id=delivery.id).update(valid_until=timezone.now() - timedelta(days=1))
    DeactivateInactiveEnrollmentsJob().run()


def _send_certificate_form(enrollment):
    enrollment.status = EnrollmentStatus.COMPLETED
    enrollment.send_certificate_form()


def _send_verification(enrollment):
    enrollment.delete()
    type(enrollment.course).objects.filter(id=enrollment.course.id).update(enabled=True)
    EnrollCommand(
        email=enrollment.learner.email,
        course_slug=enrollment.course.slug,
        organization_id=enrollment.course.organization_id,
    ).execute()


# How each email a course sends is sent, and the translated part of its subject. An email
# whose author writes the subject has none.
EMAILS = {
    "lesson": (_send_lesson, None),
    "quiz": (_send_quiz, None),
    "quiz reminder": (_send_quiz_reminder, "Reminder: Quiz 'Quiz' is due soon"),
    "assignment": (_send_assignment, None),
    "assignment reminder": (_send_assignment_reminder, "Reminder: Assignment 'Essay' is due soon"),
    "assignment review": (_send_assignment_review, "Your assignment has been approved"),
    "decision": (_send_decision, None),
    "decision reminder": (_send_decision_reminder, "Reminder: Which?"),
    "gate": (_send_gate, None),
    "gate unlocked": (_send_gate_unlocked, None),
    "gate expired": (_send_gate_expired, "Your enrollment in {course} has ended"),
    "deactivation": (_send_deactivation, "Your deadline has passed — enrollment deactivated"),
    "certificate form": (_send_certificate_form, "Finalize your Certificate"),
    "verification": (_send_verification, "Verify your enrollment"),
    "verification reminder": (
        enrollment_emails.send_verification_reminder,
        "Reminder: verify your enrollment in {course}",
    ),
    "enrollment": (enrollment_emails.send_enrollment_email, None),
    "enrollment reminder": (
        enrollment_emails.send_enrollment_reminder,
        "Your enrollment in {course} is still waiting",
    ),
    "welcome": (enrollment_emails.send_welcome_email, "Enrollment Verified"),
}


@pytest.mark.parametrize("name", EMAILS)
def test_every_course_email_is_in_the_language_of_the_course(name, language, active_enrollment, settings):
    settings.DJANGO_EMAIL_LEARNING = {**settings.DJANGO_EMAIL_LEARNING, "AMP_ENABLED": True}
    code, direction = language
    send, subject = EMAILS[name]

    # Whoever triggers the email may use another language.
    with translation.override("fr"):
        send(active_enrollment)
        assert translation.get_language() == "fr"

    message = mail.outbox[-1]
    if name == "deactivation":
        assert f"the [{code}] quiz Quiz has passed" in message.body
    if subject:
        assert message.subject == f"[{code}] {subject.format(course=active_enrollment.course.title)}"
    assert message.alternatives
    for html, _mimetype in message.alternatives:
        assert f'lang="{code}" dir="{direction}"' in re.search(r"<html[^>]*>", html).group()
        if "Hello there," in html:
            assert f"[{code}] Hello there," in html
    if "Hello there," in message.body:
        assert f"[{code}] Hello there," in message.body


def test_every_module_that_sends_an_email_chooses_its_language():
    package = Path(django_email_learning.__file__).parent
    senders = [path for path in package.rglob("*.py") if "EmailMultiAlternatives(" in path.read_text()]
    for path in senders:
        assert "language_of(" in path.read_text(), f"{path} sends an email without choosing its language"


def test_a_project_without_a_translation_keeps_its_own_language(course, active_enrollment):
    # Untranslated text must not be labelled as Arabic and laid out from right to left.
    _set_language(course, "ar")

    _send_certificate_form(active_enrollment)

    assert mail.outbox[-1].subject == "Finalize your Certificate"
    assert '<html lang="en-us" dir="ltr">' in mail.outbox[-1].alternatives[0][0]


@pytest.mark.parametrize("staff_language", ["fr", "ar"])
def test_an_email_does_not_follow_the_language_of_staff(catalogs, course, active_enrollment, staff_language):
    # The project has no Dutch translation.
    _set_language(course, "nl")

    with translation.override(staff_language):
        _send_assignment_review(active_enrollment)
        assert translation.get_language() == staff_language

    assert mail.outbox[-1].subject == "Your assignment has been approved"
    assert '<html lang="en-us" dir="ltr">' in mail.outbox[-1].alternatives[0][0]


def test_a_page_without_a_translation_keeps_the_language_of_the_visitor(
    catalogs, course, content_delivery, anonymous_client
):
    _set_language(course, "nl")

    with translation.override("ar"):
        response = _get(anonymous_client, "quiz_public_view", _token(content_delivery))

    _assert_page(response, ("ar", "rtl"))


def test_a_language_the_project_does_not_support_is_not_activated(catalogs, course, settings):
    settings.LANGUAGES = [("en", "English"), ("de", "German")]
    _set_language(course, "ar")

    with language_of(course):
        assert translation.get_language() == "en-us"


@pytest.mark.parametrize("active, expected", [("en-gb", "en-gb"), ("de", "en")])
def test_an_english_course_keeps_the_english_of_the_project(course, active, expected):
    with translation.override(active), language_of(course):
        assert translation.get_language() == expected


def test_the_language_is_restored_after_an_error(catalogs, course):
    _set_language(course, "ar")
    with translation.override("fr"):
        with pytest.raises(ValueError), language_of(course):
            raise ValueError
        assert translation.get_language() == "fr"


def _get(client, name, token, **headers):
    return client.get(reverse(f"django_email_learning:personalised:{name}"), {"token": token}, headers=headers)


def _token(delivery, **kwargs):
    return jwt_service.generate_jwt({"delivery_id": delivery.id, "delivery_hash": delivery.hash_value}, **kwargs)


def _assert_page(response, language):
    code, direction = language
    html = response.content.decode()
    assert f'<html lang="{code}">' in html
    assert ('<body dir="rtl">' in html) == (direction == "rtl")
    assert response.context["appContext"]["direction"] == direction
    assert response.headers["Content-Language"] == code


def test_the_page_of_a_link_is_in_the_language_of_the_course(language, content_delivery, anonymous_client):
    response = _get(anonymous_client, "quiz_public_view", _token(content_delivery), accept_language="fr")

    _assert_page(response, language)
    assert response.context["appContext"]["localeMessages"]["submit"] == f"[{language[0]}] Submit"


def test_the_page_of_a_used_link_is_in_the_language_of_the_course(language, content_delivery, anonymous_client):
    token = _token(content_delivery)
    content_delivery.update_hash()

    response = _get(anonymous_client, "quiz_public_view", token)

    assert response.status_code == 410
    _assert_page(response, language)
    assert response.context["appContext"]["errorMessage"].startswith(f"[{language[0]}] ")


def test_the_page_of_an_expired_link_is_in_the_language_of_the_course(language, content_delivery, anonymous_client):
    response = _get(anonymous_client, "quiz_public_view", _token(content_delivery, expiration_seconds=-60))

    assert response.status_code == 410
    _assert_page(response, language)
    assert response.context["appContext"]["errorMessage"] == f"[{language[0]}] The link has expired."


def test_the_unsubscribe_page_is_in_the_language_of_the_course(language, active_enrollment, anonymous_client):
    link = active_enrollment.course.generate_unsubscribe_link(active_enrollment.learner.email)

    _assert_page(anonymous_client.get(link.removeprefix("http://localhost:8000")), language)

    token = link.split("token=")[1]
    url = reverse("django_email_learning:personalised:unsubscribe")
    _assert_page(anonymous_client.post(url, {"token": token, "confirm": "on"}), language)


@pytest.mark.parametrize("token", ["", "not-a-token"])
def test_a_link_of_no_course_keeps_the_language_of_the_request(catalogs, db, anonymous_client, token):
    response = _get(anonymous_client, "quiz_public_view", token)

    assert response.status_code == 400
    assert '<html lang="en-us">' in response.content.decode()


@pytest.mark.parametrize("code, date", [("en", "March 05, 2026"), ("de", "5. März 2026"), ("ar", "5 مارس، 2026")])
def test_the_certificate_is_in_the_language_of_the_course(
    catalogs, course, active_enrollment, anonymous_client, code, date, tmp_path, settings
):
    settings.MEDIA_ROOT = tmp_path / "media"
    _set_language(course, code)
    certificate = Certificate.objects.create(enrollment=active_enrollment, name_on_certificate="Ada")
    Certificate.objects.filter(id=certificate.id).update(issued_at=datetime(2026, 3, 5, 12, tzinfo=UTC))

    url = reverse(
        "django_email_learning:personalised:certificate",
        kwargs={"certificate_number": certificate.certificate_number},
    )
    response = anonymous_client.get(url)

    _assert_page(response, ("en-us" if code == "en" else code, "rtl" if code == "ar" else "ltr"))
    assert response.context["appContext"]["issueDate"] == date


def test_the_answer_to_a_submission_is_in_the_language_of_the_course(language, content_delivery, anonymous_client):
    question = content_delivery.course_content.quiz.questions.first()
    url = reverse("django_email_learning:api_personalised:quiz_submission")

    def submit(token):
        payload = {"token": token, "answers": [{"id": question.id, "answers": []}]}
        return anonymous_client.post(url, json.dumps(payload), content_type="application/json")

    assert submit(_token(content_delivery, expiration_seconds=-60)).json()["error"] == (
        f"[{language[0]}] Token is expired"
    )
    content_delivery.course_content.quiz.limited_attempts = False
    content_delivery.course_content.quiz.save()
    assert submit(_token(content_delivery)).json()["message"] == (
        f"[{language[0]}] You have failed the quiz with score 0. Please review the material and try again."
    )


@pytest.fixture
def subscriber(language, course):
    newsletter = Newsletter.objects.create(title="News", organization=course.organization, language=language[0])
    return NewsletterSubscriber.objects.create(newsletter=newsletter, email="reader@example.com")


def test_newsletter_emails_are_in_the_language_of_the_newsletter(language, subscriber):
    code, direction = language
    expected = f'<html lang="{code}" dir="{direction}">'

    _send_newsletter_confirmation_email(subscriber)
    assert mail.outbox[-1].subject == f"[{code}] Confirm your newsletter subscription"
    assert expected in mail.outbox[-1].alternatives[0][0]

    sendout = Sendout.objects.create(
        newsletter=subscriber.newsletter, subject="Issue 1", body="<p>Hi</p>", scheduled_at=timezone.now()
    )
    SendNewslettersJob()._send_to_subscriber(sendout, subscriber.email, subscriber.unsubscribe_token)
    assert f"[{code}] To unsubscribe, visit: http" in mail.outbox[-1].body
    assert expected in mail.outbox[-1].alternatives[0][0]


def test_newsletter_pages_are_in_the_language_of_the_newsletter(language, subscriber, anonymous_client):
    code, _direction = language

    def url(name, token):
        return reverse(f"django_email_learning:public:{name}", kwargs={"token": token})

    confirmed = anonymous_client.get(url("newsletter_confirm_subscription", subscriber.confirm_token))
    unsubscribed = anonymous_client.post(url("newsletter_unsubscribe", subscriber.unsubscribe_token))

    for response, text in ((confirmed, "Subscription confirmed"), (unsubscribed, "been unsubscribed")):
        assert f'<html lang="{code}"' in response.content.decode()
        assert f"[{code}] " in response.content.decode()
        assert text in response.content.decode()
        assert response.headers["Content-Language"] == code
