"""A quiz that does not block progress is optional: its deadline moves the course on, not the quiz away."""

from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from django_email_learning.jobs.deactivate_inactive_enrollments_job import DeactivateInactiveEnrollmentsJob
from django_email_learning.jobs.deliver_contents_job import DeliverContentsJob
from django_email_learning.models import (
    ContentDelivery,
    ContentTrack,
    ContentTransition,
    CourseContent,
    DeactivationReason,
    DeliverySchedule,
    DeliveryStatus,
    EnrollmentStatus,
    Lesson,
    QuizSubmission,
    TransitionCondition,
)
from django_email_learning.services import jwt_service

SUBMIT_URL = reverse("django_email_learning:api_personalised:quiz_submission")
PAGE_URL = reverse("django_email_learning:personalised:quiz_public_view")


@pytest.fixture
def practice_delivery(content_delivery):
    quiz = content_delivery.course_content.quiz
    quiz.is_blocking = False
    quiz.save()
    return content_delivery


@pytest.fixture
def next_lesson(practice_delivery):
    content = practice_delivery.course_content
    return CourseContent.objects.create(
        course=content.course,
        priority=content.priority + 1,
        type="lesson",
        lesson=Lesson.objects.create(title="Next lesson", content="Next"),
        waiting_period=3600,
        is_published=True,
    )


def _token(delivery, expired=False):
    return jwt_service.generate_jwt(
        {"delivery_id": delivery.id, "delivery_hash": delivery.hash_value},
        exp=timezone.now() + timedelta(days=-1 if expired else 1),
    )


def _submit(client, delivery, token):
    answers = [{"id": q.id, "answers": []} for q in delivery.course_content.quiz.questions.all()]
    return client.post(SUBMIT_URL, data={"token": token, "answers": answers}, content_type="application/json")


def _set_status(delivery, status):
    delivery.enrollment.status = status
    if status == EnrollmentStatus.DEACTIVATED:
        delivery.enrollment.deactivation_reason = DeactivationReason.INACTIVE
    delivery.enrollment.save()


def _pass_deadline(delivery):
    ContentDelivery.objects.filter(id=delivery.id).update(valid_until=timezone.now() - timedelta(minutes=1))
    DeactivateInactiveEnrollmentsJob().run()


def test_an_expired_practice_link_still_opens_and_accepts_answers(practice_delivery, next_lesson, anonymous_client):
    token = _token(practice_delivery, expired=True)

    assert anonymous_client.get(f"{PAGE_URL}?token={token}").status_code == 200
    assert _submit(anonymous_client, practice_delivery, token).status_code == 200


def test_an_expired_blocking_link_is_refused(content_delivery, anonymous_client):
    token = _token(content_delivery, expired=True)

    assert anonymous_client.get(f"{PAGE_URL}?token={token}").status_code == 410
    assert _submit(anonymous_client, content_delivery, token).status_code == 410


def test_a_practice_quiz_can_be_taken_after_the_course_is_completed(practice_delivery, next_lesson, anonymous_client):
    _set_status(practice_delivery, EnrollmentStatus.COMPLETED)
    token = _token(practice_delivery)

    assert anonymous_client.get(f"{PAGE_URL}?token={token}").status_code == 200
    assert _submit(anonymous_client, practice_delivery, token).status_code == 200
    assert QuizSubmission.objects.filter(delivery=practice_delivery).count() == 1
    assert not ContentDelivery.objects.filter(course_content=next_lesson).exists()
    practice_delivery.enrollment.refresh_from_db()
    assert practice_delivery.enrollment.status == EnrollmentStatus.COMPLETED


@pytest.mark.parametrize(
    "is_blocking,status", [(True, EnrollmentStatus.COMPLETED), (False, EnrollmentStatus.DEACTIVATED)]
)
def test_other_quizzes_stay_closed_once_the_enrollment_is_over(
    practice_delivery, anonymous_client, is_blocking, status
):
    practice_delivery.course_content.quiz.is_blocking = is_blocking
    practice_delivery.course_content.quiz.save()
    _set_status(practice_delivery, status)
    token = _token(practice_delivery)

    assert anonymous_client.get(f"{PAGE_URL}?token={token}").status_code == 410
    assert _submit(anonymous_client, practice_delivery, token).status_code == 400


def test_a_late_answer_does_not_send_the_next_lesson_again(practice_delivery, next_lesson, anonymous_client):
    _pass_deadline(practice_delivery)
    assert DeliverySchedule.objects.filter(delivery__course_content=next_lesson).count() == 1

    assert _submit(anonymous_client, practice_delivery, _token(practice_delivery)).status_code == 200

    assert DeliverySchedule.objects.filter(delivery__course_content=next_lesson).count() == 1


def test_a_late_answer_to_a_routing_quiz_does_not_move_the_learner_again(
    practice_delivery, next_lesson, anonymous_client
):
    content = practice_delivery.course_content
    track = ContentTrack.objects.create(course=content.course, name="Extra", merge_into=next_lesson)
    extra = CourseContent.objects.create(
        course=content.course,
        track=track,
        priority=1,
        type="lesson",
        lesson=Lesson.objects.create(title="Extra lesson", content="Extra"),
        waiting_period=60,
        is_published=True,
    )
    ContentTransition.objects.create(source=content, order=1, condition=TransitionCondition.DEFAULT, target=track)
    _pass_deadline(practice_delivery)

    assert _submit(anonymous_client, practice_delivery, _token(practice_delivery)).status_code == 200

    assert DeliverySchedule.objects.filter(delivery__course_content=next_lesson).count() == 1
    assert not ContentDelivery.objects.filter(course_content=extra).exists()


def test_an_answer_in_time_sends_the_next_lesson_once(practice_delivery, next_lesson, anonymous_client):
    practice_delivery.course_content.quiz.limited_attempts = False
    practice_delivery.course_content.quiz.save()
    _submit(anonymous_client, practice_delivery, _token(practice_delivery))
    _submit(anonymous_client, practice_delivery, _token(practice_delivery))

    assert DeliverySchedule.objects.filter(delivery__course_content=next_lesson).count() == 1


@pytest.fixture
def waiting_schedule(content_delivery):
    """A quiz created 10 days ago, whose waiting period has only just ended."""
    content_delivery.delivery_schedules.all().delete()
    now = timezone.now()
    ContentDelivery.objects.filter(id=content_delivery.id).update(
        valid_until=now + timedelta(days=4), remind_at=now + timedelta(days=3)
    )
    schedule = DeliverySchedule.objects.create(delivery=content_delivery, time=now)
    schedule.generate_link()
    return schedule


def test_the_deadline_and_reminder_count_from_when_the_quiz_is_sent(waiting_schedule):
    DeliverContentsJob().run()

    waiting_schedule.refresh_from_db()
    assert waiting_schedule.status == DeliveryStatus.DELIVERED
    delivery = waiting_schedule.delivery
    minute = timedelta(minutes=1)
    assert delivery.valid_until == pytest.approx(timezone.now() + timedelta(days=14), abs=minute)
    assert delivery.remind_at == pytest.approx(timezone.now() + timedelta(days=13), abs=minute)
    exp = jwt_service.decode_jwt(parse_qs(urlparse(waiting_schedule.link).query)["token"][0])["exp"]
    assert exp == pytest.approx(delivery.valid_until.timestamp(), abs=60)


def test_a_quiz_that_is_still_waiting_to_be_sent_cannot_miss_its_deadline(waiting_schedule):
    DeliverySchedule.objects.filter(id=waiting_schedule.id).update(time=timezone.now() + timedelta(days=1))
    mail.outbox.clear()

    _pass_deadline(waiting_schedule.delivery)

    enrollment = waiting_schedule.delivery.enrollment
    enrollment.refresh_from_db()
    assert enrollment.status == EnrollmentStatus.ACTIVE
    assert mail.outbox == []


def test_sending_a_quiz_again_after_the_learner_moved_on_does_not_restart_its_deadline(practice_delivery, next_lesson):
    _pass_deadline(practice_delivery)
    DeliverySchedule.objects.create(delivery=practice_delivery).generate_link()

    DeliverContentsJob().run()

    practice_delivery.refresh_from_db()
    assert practice_delivery.valid_until is None


def test_a_blocking_quiz_the_course_has_passed_by_does_not_end_the_enrollment(waiting_schedule):
    content = waiting_schedule.delivery.course_content
    CourseContent.objects.create(
        course=content.course,
        priority=content.priority + 1,
        type="lesson",
        lesson=Lesson.objects.create(title="Next lesson", content="Next"),
        waiting_period=3600,
        is_published=True,
    )
    CourseContent.objects.filter(id=content.id).update(is_published=False)
    DeliverContentsJob().run()

    _pass_deadline(waiting_schedule.delivery)

    enrollment = waiting_schedule.delivery.enrollment
    enrollment.refresh_from_db()
    assert enrollment.status == EnrollmentStatus.ACTIVE


def test_a_late_answer_to_the_last_quiz_completes_the_course(practice_delivery, anonymous_client):
    _pass_deadline(practice_delivery)

    _submit(anonymous_client, practice_delivery, _token(practice_delivery, expired=True))

    practice_delivery.enrollment.refresh_from_db()
    assert practice_delivery.enrollment.status == EnrollmentStatus.COMPLETED
