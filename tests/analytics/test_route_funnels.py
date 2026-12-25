import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from django_email_learning.analytics.routes import MAX_ROUTES
from django_email_learning.models import (
    ContentDelivery,
    ContentTrack,
    ContentTransition,
    CourseContent,
    DecisionOption,
    DecisionPoint,
    DecisionResponse,
    DeliverySchedule,
    DeliveryStatus,
    Enrollment,
    EnrollmentStatus,
    Learner,
    Lesson,
    Quiz,
    QuizSubmission,
)

URL = reverse("django_email_learning:api_analytics:completion_funnel", kwargs={"organization_id": 1})


def make_lesson(course, title, priority, track=None, is_published=True):
    return CourseContent.objects.create(
        course=course,
        track=track,
        priority=priority,
        type="lesson",
        lesson=Lesson.objects.create(title=title, content="..."),
        waiting_period=3600,
        is_published=is_published,
    )


def make_quiz(course, title, priority, track=None):
    return CourseContent.objects.create(
        course=course,
        track=track,
        priority=priority,
        type="quiz",
        quiz=Quiz.objects.create(title=title, required_score=70, deadline_days=7, selection_strategy="all"),
        waiting_period=3600,
        is_published=True,
    )


def route_onto(source, track, order=1, condition="failed"):
    return ContentTransition.objects.create(source=source, order=order, condition=condition, target=track)


def enroll(course, route, scheduled=()):
    number = Learner.objects.count()
    enrollment = Enrollment.objects.create(
        learner=Learner.objects.create(email=f"learner{number}@example.com", organization_id=1), course=course
    )
    for content in route:
        delivery = ContentDelivery.objects.create(enrollment=enrollment, course_content=content)
        # Sent twice, as a repeated quiz is: a learner still counts once.
        DeliverySchedule.objects.create(delivery=delivery, status=DeliveryStatus.DELIVERED)
        DeliverySchedule.objects.create(delivery=delivery, status=DeliveryStatus.DELIVERED)
    for content in scheduled:
        delivery = ContentDelivery.objects.create(enrollment=enrollment, course_content=content)
        DeliverySchedule.objects.create(delivery=delivery, status=DeliveryStatus.SCHEDULED)
    return enrollment


def funnel(client, course):
    response = client.get(f"{URL}?course_id={course.id}")
    assert response.status_code == 200
    courses = response.json()["branching_courses"]
    return courses[0] if courses else None


def rows(items):
    return [(item["title"], item["learners_reached"]) for item in items]


@pytest.fixture
def branched(db, course):
    """Main path: Intro, Check, Extra, Wrap up. Failing Check leads to Remedial, which skips Extra."""

    class Shape:
        intro = make_lesson(course, "Intro", 1)
        check = make_quiz(course, "Check", 2)
        extra = make_lesson(course, "Extra", 3)
        wrap_up = make_lesson(course, "Wrap up", 4)
        remedial = ContentTrack.objects.create(course=course, name="Remedial", merge_into=wrap_up)
        remedial_1 = make_lesson(course, "Remedial 1", 1, remedial)
        remedial_2 = make_lesson(course, "Remedial 2", 2, remedial)

    route_onto(Shape.check, Shape.remedial)
    return Shape


def test_each_route_shows_its_own_content_in_order(editor_client, course, branched):
    b = branched
    enroll(course, [b.intro, b.check, b.extra, b.wrap_up])
    enroll(course, [b.intro, b.check, b.extra])
    enroll(course, [b.intro, b.check, b.remedial_1])

    main, remedial = funnel(editor_client, course)["routes"]

    assert (main["track_names"], main["learners"]) == ([], 2)
    assert rows(main["data"]) == [("Intro", 2), ("Check", 2), ("Extra", 2), ("Wrap up", 1)]
    assert (remedial["track_names"], remedial["learners"]) == (["Remedial"], 1)
    assert rows(remedial["data"]) == [("Intro", 1), ("Check", 1), ("Remedial 1", 1), ("Remedial 2", 0), ("Wrap up", 0)]


def test_learners_who_stop_before_the_branch_are_only_in_the_shared_funnel(editor_client, course, branched):
    b = branched
    enroll(course, [b.intro])
    enroll(course, [b.intro, b.check])
    enroll(course, [b.intro, b.check], scheduled=[b.remedial_1])
    enroll(course, [b.intro, b.check, b.extra])

    result = funnel(editor_client, course)

    assert rows(result["before_branch"]) == [("Intro", 4), ("Check", 3)]
    assert [route["learners"] for route in result["routes"]] == [1]


@pytest.fixture
def optional_part(db, course):
    """Main path: Ask, Optional lesson, Optional quiz, Next. Answering no skips to Next over an empty track."""

    class Shape:
        decision = DecisionPoint.objects.create(title="Ask", prompt="Do you want the optional lessons?")
        yes = DecisionOption.objects.create(decision=decision, text="Yes", order=1)
        no = DecisionOption.objects.create(decision=decision, text="No", order=2)
        ask = CourseContent.objects.create(
            course=course, priority=1, type="decision", decision=decision, waiting_period=3600, is_published=True
        )
        lesson = make_lesson(course, "Optional lesson", 2)
        quiz = make_quiz(course, "Optional quiz", 3)
        following = make_lesson(course, "Next", 4)
        skip = ContentTrack.objects.create(course=course, name="Skip", merge_into=following)

    ContentTransition.objects.create(
        source=Shape.ask, order=1, condition="option_selected", option=Shape.no, target=Shape.skip
    )
    return Shape


def answer(enrollment, content, option):
    DecisionResponse.objects.create(delivery=enrollment.content_deliveries.get(course_content=content), option=option)


def test_skipping_over_an_empty_track_is_a_route(editor_client, course, optional_part):
    o = optional_part
    for route in ([o.ask, o.lesson, o.quiz, o.following], [o.ask, o.lesson, o.quiz]):
        answer(enroll(course, route), o.ask, o.yes)
    for _ in range(3):
        answer(enroll(course, [o.ask, o.following]), o.ask, o.no)

    skipped, main = funnel(editor_client, course)["routes"]

    assert (skipped["track_names"], skipped["learners"]) == (["Skip"], 3)
    assert rows(skipped["data"]) == [("Ask", 3), ("Next", 3)]
    assert (main["track_names"], main["learners"]) == ([], 2)
    assert rows(main["data"]) == [("Ask", 2), ("Optional lesson", 2), ("Optional quiz", 2), ("Next", 1)]


def test_an_empty_track_that_ends_the_course_is_a_route(editor_client, course, optional_part):
    o = optional_part
    ContentTrack.objects.filter(id=o.skip.id).update(merge_into=None)
    enrollment = enroll(course, [o.ask])
    answer(enrollment, o.ask, o.no)
    Enrollment.objects.filter(id=enrollment.id).update(status=EnrollmentStatus.COMPLETED)

    (route,) = funnel(editor_client, course)["routes"]

    assert (route["track_names"], rows(route["data"])) == (["Skip"], [("Ask", 1)])


def test_an_answer_counts_once_what_follows_it_is_sent(editor_client, course, optional_part):
    o = optional_part
    answer(enroll(course, [o.ask], scheduled=[o.following]), o.ask, o.no)

    assert funnel(editor_client, course)["routes"] == []


def test_an_answer_given_before_the_rule_existed_is_not_a_skip(editor_client, course, optional_part):
    o = optional_part
    answer(enroll(course, [o.ask, o.lesson]), o.ask, o.no)

    (route,) = funnel(editor_client, course)["routes"]

    assert route["track_names"] == []


def test_the_first_quiz_result_decides_a_skip(editor_client, course, branched):
    b = branched
    skip = ContentTrack.objects.create(course=course, name="Skip", merge_into=b.wrap_up)
    route_onto(b.check, skip, order=2, condition="passed")
    delivery = enroll(course, [b.intro, b.check, b.wrap_up]).content_deliveries.get(course_content=b.check)
    QuizSubmission.objects.create(delivery=delivery, score=90, is_passed=True)
    QuizSubmission.objects.create(delivery=delivery, score=10, is_passed=False)

    (route,) = funnel(editor_client, course)["routes"]

    assert (route["track_names"], rows(route["data"])) == (["Skip"], [("Intro", 1), ("Check", 1), ("Wrap up", 1)])


def test_a_nested_track_is_a_route_of_its_own(editor_client, course, branched):
    b = branched
    retry = make_quiz(course, "Retry", 3, b.remedial)
    last = make_lesson(course, "Remedial last", 4, b.remedial)
    deep = ContentTrack.objects.create(course=course, name="Deep", parent_track=b.remedial, merge_into=last)
    deep_lesson = make_lesson(course, "Deep lesson", 1, deep)
    route_onto(retry, deep)
    enroll(course, [b.intro, b.check, b.remedial_1, b.remedial_2, retry, deep_lesson])

    (route,) = funnel(editor_client, course)["routes"]

    assert route["track_names"] == ["Remedial", "Deep"]
    assert [title for title, _ in rows(route["data"])] == [
        "Intro",
        "Check",
        "Remedial 1",
        "Remedial 2",
        "Retry",
        "Deep lesson",
        "Remedial last",
        "Wrap up",
    ]


def test_a_track_follows_the_last_content_routing_onto_it(editor_client, course, branched):
    b = branched
    second_check = make_quiz(course, "Second check", 5)
    end = make_lesson(course, "End", 6)
    late = ContentTrack.objects.create(course=course, name="Late", merge_into=end)
    late_lesson = make_lesson(course, "Late lesson", 1, late)
    route_onto(b.check, late, order=2, condition="passed")
    route_onto(second_check, late)
    enroll(course, [b.intro, b.check, b.extra, b.wrap_up, second_check, late_lesson, end])

    (route,) = funnel(editor_client, course)["routes"]

    assert [title for title, _ in rows(route["data"])] == [
        "Intro",
        "Check",
        "Extra",
        "Wrap up",
        "Second check",
        "Late lesson",
        "End",
    ]


def test_a_route_taken_before_its_rule_was_removed_is_kept(editor_client, course, branched):
    b = branched
    enroll(course, [b.intro, b.check, b.remedial_1])
    ContentTransition.objects.all().delete()

    result = funnel(editor_client, course)

    assert result["before_branch"] == []
    assert [title for title, _ in rows(result["routes"][0]["data"])] == [
        "Intro",
        "Check",
        "Remedial 1",
        "Remedial 2",
        "Wrap up",
    ]


def test_unpublished_content_is_left_out(editor_client, course, branched):
    b = branched
    enroll(course, [b.intro, b.check, b.remedial_1])
    CourseContent.objects.filter(id=b.remedial_1.id).update(is_published=False)

    (route,) = funnel(editor_client, course)["routes"]

    assert route["track_names"] == ["Remedial"]
    assert "Remedial 1" not in dict(rows(route["data"]))


def test_the_least_taken_routes_are_combined(editor_client, course, branched):
    b = branched
    for number in range(MAX_ROUTES + 1):
        track = ContentTrack.objects.create(course=course, name=f"Track {number}")
        enroll(course, [b.intro, b.check, make_lesson(course, f"Lesson {number}", 1, track)])
    enroll(course, [b.intro, b.check, b.extra])
    enroll(course, [b.intro, b.check, b.extra])

    result = funnel(editor_client, course)

    assert len(result["routes"]) == MAX_ROUTES
    assert result["routes"][0]["track_names"] == []
    assert (result["other_routes"], result["other_routes_learners"]) == (2, 2)


def test_a_course_without_branches_has_no_routes(editor_client, course):
    enroll(course, [make_lesson(course, "Intro", 1)])
    ContentTrack.objects.create(course=course, name="Not used yet")

    assert funnel(editor_client, course) is None


def test_more_learners_do_not_cost_more_queries(editor_client, course, branched):
    b = branched

    def queries():
        with CaptureQueriesContext(
            connection,
        ) as captured:
            funnel(editor_client, course)
        return len(captured)

    enroll(course, [b.intro, b.check, b.remedial_1])
    before = queries()
    for _ in range(5):
        enroll(course, [b.intro, b.check, b.remedial_1])
    assert queries() == before
