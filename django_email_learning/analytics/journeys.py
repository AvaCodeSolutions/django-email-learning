"""What each learner on a branching course was sent, and the tracks that took them onto.

Sent content shows most of the tracks a learner was routed onto, but a track without
content, used to skip part of the course, leaves no delivery of its own. It is recognized
by the answer or score that routes onto it.
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from django_email_learning.models import (
    ContentDelivery,
    ContentTransition,
    CourseContent,
    DecisionResponse,
    EnrollmentStatus,
    QuizSubmission,
)
from django_email_learning.models.course_contents import DecisionOutcome, QuizOutcome, RoutingOutcome
from django_email_learning.models.enums.delivery_status import DeliveryStatus
from django_email_learning.services.content_sequence_service import contents_after
from django_email_learning.services.course_graph import CourseGraph


@dataclass
class Journey:
    status: str
    # Content ids in the order they were sent.
    sent: list[int] = field(default_factory=list)
    # What the learner produced on the content that branches, by content id.
    outcomes: dict[int, RoutingOutcome] = field(default_factory=dict)

    @property
    def completed(self) -> bool:
        return self.status == EnrollmentStatus.COMPLETED


def rules_by_course(course_ids: Iterable[int]) -> dict[int, list[ContentTransition]]:
    """The routing rules of each course, those on one content in the order they are evaluated."""
    rules: dict[int, list[ContentTransition]] = defaultdict(list)
    for rule in (
        ContentTransition.objects.filter(source__course_id__in=course_ids)
        .select_related("source")
        .order_by("source_id", "order")
    ):
        rules[rule.source.course_id].append(rule)
    return rules


def journeys_by_course(
    course_ids: Iterable[int], rules: dict[int, list[ContentTransition]]
) -> dict[int, list[Journey]]:
    """The journey of every learner who was sent anything, by course."""
    journeys: dict[int, dict[int, Journey]] = defaultdict(dict)
    for _, course_id, enrollment_id, status, content_id in (
        ContentDelivery.objects.filter(
            enrollment__course_id__in=course_ids,
            delivery_schedules__status=DeliveryStatus.DELIVERED,
        )
        .order_by("id")
        .values_list("id", "enrollment__course_id", "enrollment_id", "enrollment__status", "course_content_id")
        .distinct()
    ):
        journeys[course_id].setdefault(enrollment_id, Journey(status=status)).sent.append(content_id)
    for course_id, enrollment_id, content_id, outcome in _outcomes(rules):
        if enrollment_id in journeys[course_id]:
            # The first result is the one that routes; later ones change nothing.
            journeys[course_id][enrollment_id].outcomes.setdefault(content_id, outcome)
    return defaultdict(list, {course_id: list(by_id.values()) for course_id, by_id in journeys.items()})


def _outcomes(rules: dict[int, list[ContentTransition]]) -> Iterator[tuple[int, int, int, RoutingOutcome]]:
    """The course, enrollment, content and result of everything learners produced on content with rules."""
    source_ids = {rule.source_id for course_rules in rules.values() for rule in course_rules}
    keys = ("delivery__enrollment__course_id", "delivery__enrollment_id", "delivery__course_content_id")
    for course_id, enrollment_id, content_id, option_id in DecisionResponse.objects.filter(
        delivery__course_content_id__in=source_ids
    ).values_list(*keys, "option_id"):
        yield course_id, enrollment_id, content_id, DecisionOutcome(option_id=option_id)
    for course_id, enrollment_id, content_id, score, is_passed in (
        QuizSubmission.objects.filter(delivery__course_content_id__in=source_ids)
        .order_by("id")
        .values_list(*keys, "score", "is_passed")
    ):
        yield course_id, enrollment_id, content_id, QuizOutcome(score=score, passed=is_passed)


def sent_contents(graph: CourseGraph, journey: Journey) -> list[CourseContent]:
    return [content for content_id in journey.sent if (content := graph.content(content_id)) is not None]


def track_steps(graph: CourseGraph, rules: list[ContentTransition], journey: Journey) -> list[int | None]:
    """The track a learner was on at each step, None being the main path.

    There is a step for each content they were sent, and one for each track without content
    they were routed over.
    """
    steps: list[int | None] = []
    sent = sent_contents(graph, journey)
    for index, content in enumerate(sent):
        steps.append(content.track_id)
        following = sent[index + 1] if index + 1 < len(sent) else None
        # Like any other track, one without content counts once the learner moves on.
        if following is None and not journey.completed:
            continue
        passed_over = _track_passed_over(graph, rules, journey, content, following)
        if passed_over is not None:
            steps.append(passed_over)
    return steps


def _track_passed_over(
    graph: CourseGraph,
    rules: list[ContentTransition],
    journey: Journey,
    source: CourseContent,
    following: CourseContent | None,
) -> int | None:
    """The track without content that `source` routed this learner over on the way to `following`."""
    outcome = journey.outcomes.get(source.id)
    if outcome is None:
        return None
    rule = next((rule for rule in rules if rule.source_id == source.id and rule.matches(outcome)), None)
    if rule is None or graph.published_on(rule.target_id):
        return None
    if following is not None:
        # Sent the very next content although the track rejoins further on: they answered
        # before this rule existed, and it never routed them.
        track = graph.track(rule.target_id)
        merge_point = graph.continuation(track) if track is not None else None
        ahead = contents_after(graph, source)
        if ahead and following.id == ahead[0].id and (merge_point is None or merge_point.id != following.id):
            return None
    return rule.target_id
