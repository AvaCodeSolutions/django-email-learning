from types import SimpleNamespace

import pytest
from django.urls import reverse

from django_email_learning.models import (
    ContentDelivery,
    ContentTrack,
    ContentTransition,
    CourseContent,
    DeactivationReason,
    DecisionOption,
    DecisionPoint,
    DecisionResponse,
    DeliverySchedule,
    DeliveryStatus,
    Enrollment,
    EnrollmentStatus,
    Learner,
    Lesson,
)

URL = reverse("django_email_learning:api_analytics:track_breakdown", kwargs={"organization_id": 1})


def make_content(course, priority, track=None, title=""):
    return CourseContent.objects.create(
        course=course,
        track=track,
        priority=priority,
        type="lesson",
        lesson=Lesson.objects.create(title=title, content="..."),
        waiting_period=3600,
        is_published=True,
    )


@pytest.fixture
def branched_course(db, course):
    """Spine: Intro(1), Checkpoint(2), Wrap up(3).

    Remedial is one lesson that rejoins at Wrap up; Deep branches off Remedial and rejoins it.
    """
    intro = make_content(course, 1, title="Intro")
    checkpoint = make_content(course, 2, title="Checkpoint")
    wrap_up = make_content(course, 3, title="Wrap up")
    remedial = ContentTrack.objects.create(course=course, name="Remedial", merge_into=wrap_up)
    remedial_lesson = make_content(course, 1, remedial, title="Remedial lesson")
    deep = ContentTrack.objects.create(course=course, name="Deep", parent_track=remedial, merge_into=remedial_lesson)
    deep_lesson = make_content(course, 1, deep, title="Deep lesson")
    return SimpleNamespace(
        course=course,
        intro=intro,
        checkpoint=checkpoint,
        wrap_up=wrap_up,
        remedial_lesson=remedial_lesson,
        deep_lesson=deep_lesson,
    )


def enroll(course, email, route, status=EnrollmentStatus.ACTIVE):
    enrollment = Enrollment.objects.create(
        learner=Learner.objects.create(email=email, organization_id=1),
        course=course,
        status=EnrollmentStatus.ACTIVE,
    )
    for content in route:
        delivery = ContentDelivery.objects.create(enrollment=enrollment, course_content=content)
        DeliverySchedule.objects.create(delivery=delivery, status=DeliveryStatus.DELIVERED)
    if status != EnrollmentStatus.ACTIVE:
        enrollment.status = status
        if status == EnrollmentStatus.DEACTIVATED:
            enrollment.deactivation_reason = DeactivationReason.INACTIVE
        enrollment.save()
    return enrollment


def rows_for(client, course):
    response = client.get(f"{URL}?course_id={course.id}")
    assert response.status_code == 200
    return {row["name"]: row for row in response.json()["data"]}


def outcome(row):
    return (row["routed"], row["finished"], row["still_on_track"], row["left_course"])


def test_the_breakdown_needs_exactly_one_course(editor_client, branched_course):
    assert editor_client.get(URL).status_code == 400


def test_a_course_without_tracks_has_no_rows(editor_client, course):
    assert rows_for(editor_client, course) == {}


def test_learners_are_counted_by_how_they_left_each_track(editor_client, branched_course):
    b = branched_course
    enroll(b.course, "finished@example.com", [b.intro, b.checkpoint, b.remedial_lesson, b.wrap_up])
    enroll(b.course, "still@example.com", [b.intro, b.checkpoint, b.remedial_lesson])
    enroll(
        b.course,
        "left@example.com",
        [b.intro, b.checkpoint, b.remedial_lesson],
        status=EnrollmentStatus.DEACTIVATED,
    )
    enroll(b.course, "straight@example.com", [b.intro, b.checkpoint, b.wrap_up])

    rows = rows_for(editor_client, b.course)

    assert outcome(rows["Remedial"]) == (3, 1, 1, 1)
    assert outcome(rows["Deep"]) == (0, 0, 0, 0)


def test_branching_again_inside_a_track_is_still_being_on_it(editor_client, branched_course):
    b = branched_course
    enroll(b.course, "deep@example.com", [b.intro, b.checkpoint, b.remedial_lesson, b.deep_lesson])

    rows = rows_for(editor_client, b.course)

    assert outcome(rows["Remedial"]) == (1, 0, 1, 0)
    assert outcome(rows["Deep"]) == (1, 0, 1, 0)


def test_completing_the_course_from_a_track_counts_as_finishing_it(editor_client, branched_course):
    b = branched_course
    enroll(
        b.course,
        "done@example.com",
        [b.intro, b.checkpoint, b.remedial_lesson],
        status=EnrollmentStatus.COMPLETED,
    )

    assert outcome(rows_for(editor_client, b.course)["Remedial"]) == (1, 1, 0, 0)


def test_scheduled_content_does_not_count_as_routed_or_finished(editor_client, branched_course):
    b = branched_course
    enrollment = Enrollment.objects.create(
        learner=Learner.objects.create(email="scheduled@example.com", organization_id=1),
        course=b.course,
        status=EnrollmentStatus.ACTIVE,
    )
    routed_delivery = ContentDelivery.objects.create(enrollment=enrollment, course_content=b.remedial_lesson)
    ContentDelivery.objects.create(enrollment=enrollment, course_content=b.wrap_up)
    DeliverySchedule.objects.create(delivery=routed_delivery, status=DeliveryStatus.DELIVERED)

    assert outcome(rows_for(editor_client, b.course)["Remedial"]) == (1, 0, 1, 0)


def test_a_track_without_content_counts_the_learners_routed_over_it(editor_client, course):
    decision = DecisionPoint.objects.create(title="Ask", prompt="Do you want the optional lesson?")
    yes = DecisionOption.objects.create(decision=decision, text="Yes", order=1)
    no = DecisionOption.objects.create(decision=decision, text="No", order=2)
    ask = CourseContent.objects.create(
        course=course, priority=1, type="decision", decision=decision, waiting_period=3600, is_published=True
    )
    optional = make_content(course, 2, title="Optional")
    following = make_content(course, 3, title="Next")
    skip = ContentTrack.objects.create(course=course, name="Skip", merge_into=following)
    ContentTransition.objects.create(source=ask, order=1, condition="option_selected", option=no, target=skip)
    for email, option, route in (
        ("skipped@example.com", no, [ask, following]),
        ("took-it@example.com", yes, [ask, optional, following]),
        ("next-not-sent@example.com", no, [ask]),
    ):
        delivery = enroll(course, email, route).content_deliveries.get(course_content=ask)
        DecisionResponse.objects.create(delivery=delivery, option=option)

    assert outcome(rows_for(editor_client, course)["Skip"]) == (1, 1, 0, 0)
