"""The completion funnel of a branching course, split by the routes learners took.

A learner's route is the set of tracks they were routed onto. Counting a whole course in
one funnel would show a drop wherever a route skips content, so each route is measured
against its own content only. Learners who have not got past the first branch point have
no route yet; the content up to that point is counted across everyone instead.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from django_email_learning.analytics import serializers
from django_email_learning.analytics.journeys import (
    Journey,
    journeys_by_course,
    rules_by_course,
    sent_contents,
    track_steps,
)
from django_email_learning.models import ContentTrack, ContentTransition, CourseContent
from django_email_learning.services.content_sequence_service import contents_after
from django_email_learning.services.course_graph import CourseGraph

MAX_ROUTES = 5


@dataclass
class _Route:
    learners: int = 0
    reached: dict[int, int] = field(default_factory=lambda: defaultdict(int))
    # Where the learners still taking this route stand, which decides what is ahead of them.
    last_contents: set[int] = field(default_factory=set)


def route_funnels(organization_id: int, course_ids: list[int]) -> list[serializers.CourseRouteFunnel]:
    """A funnel per route for each course that branches. Courses without branches are left out."""
    tracks = ContentTrack.objects.filter(course__organization_id=organization_id)
    if course_ids:
        tracks = tracks.filter(course_id__in=course_ids)
    course_titles = dict(tracks.order_by("course__title").values_list("course_id", "course__title"))
    if not course_titles:
        return []

    graphs = CourseGraph.for_courses(set(course_titles))
    rules = rules_by_course(course_titles)
    journeys = journeys_by_course(course_titles, rules)

    funnels = []
    for course_id, title in course_titles.items():
        funnel = _course_funnel(graphs[course_id], title, rules[course_id], journeys[course_id])
        if funnel is not None:
            funnels.append(funnel)
    return funnels


def _course_funnel(
    graph: CourseGraph, title: str, rules: list[ContentTransition], journeys: list[Journey]
) -> serializers.CourseRouteFunnel | None:
    sources = {rule.source_id for rule in rules}
    first_branch = next((content for content in graph.published_on(None) if content.id in sources), None)

    routes: dict[frozenset[int], _Route] = defaultdict(_Route)
    reached_by_all: dict[int, int] = defaultdict(int)
    for journey in journeys:
        sent = sent_contents(graph, journey)
        for content in sent:
            reached_by_all[content.id] += 1
        entered = frozenset(step for step in track_steps(graph, rules, journey) if step is not None)
        passed_branch = first_branch is None or any(
            content.track_id is None and content.priority > first_branch.priority for content in sent
        )
        if not sent or not (entered or passed_branch):
            continue
        route = routes[entered]
        route.learners += 1
        if not journey.completed:
            route.last_contents.add(sent[-1].id)
        for content in sent:
            route.reached[content.id] += 1

    if first_branch is None and not any(routes):
        return None

    before_branch = (
        [content for content in graph.published_on(None) if content.priority <= first_branch.priority]
        if first_branch is not None
        else []
    )
    ranked = sorted(routes.items(), key=lambda item: (-item[1].learners, sorted(item[0])))
    other = ranked[MAX_ROUTES:]
    return serializers.CourseRouteFunnel(
        course_id=graph.course_id,
        course_title=title,
        before_branch=[_item(content, title, reached_by_all) for content in before_branch],
        routes=[_route_item(graph, title, rules, entered, route) for entered, route in ranked[:MAX_ROUTES]],
        other_routes=len(other),
        other_routes_learners=sum(route.learners for _, route in other),
    )


def _route_item(
    graph: CourseGraph, title: str, rules: list[ContentTransition], entered: frozenset[int], route: _Route
) -> serializers.RouteFunnel:
    shown = set(route.reached)
    for content_id in route.last_contents:
        if (standing_on := graph.content(content_id)) is not None:
            shown.update(content.id for content in contents_after(graph, standing_on))
    contents, track_ids = _in_route_order(graph, rules, entered)
    return serializers.RouteFunnel(
        track_ids=track_ids,
        track_names=[track.name for track_id in track_ids if (track := graph.track(track_id)) is not None],
        learners=route.learners,
        data=[_item(content, title, route.reached) for content in contents if content.id in shown],
    )


def _in_route_order(
    graph: CourseGraph, rules: list[ContentTransition], entered: frozenset[int]
) -> tuple[list[CourseContent], list[int]]:
    """Published content on the main path and the entered tracks, and those tracks, as learners meet them.

    A track follows the last content that routes onto it, so content between two branch
    points onto the same track stays ahead of it. A track nothing routes onto any more goes
    right before the content it rejoins at.
    """
    targets: dict[int, list[int]] = defaultdict(list)
    waiting_for: dict[int, set[int]] = {track_id: set() for track_id in entered}
    for rule in rules:
        source_id, target_id = rule.source_id, rule.target_id
        source = graph.content(source_id)
        if target_id not in entered or source is None or not source.is_published:
            continue
        if source.track_id is None or source.track_id in entered:
            targets[source_id].append(target_id)
            waiting_for[target_id].add(source_id)
    rejoining: dict[int, list[int]] = defaultdict(list)
    for track_id in sorted(entered):
        track = graph.track(track_id)
        merge_point = graph.continuation(track) if track is not None else None
        if not waiting_for[track_id] and merge_point is not None:
            rejoining[merge_point.id].append(track_id)

    contents: list[CourseContent] = []
    placed: list[int] = []

    def place(track_id: int) -> None:
        if track_id not in placed:
            placed.append(track_id)
            walk(track_id)

    def walk(track_id: int | None) -> None:
        for content in graph.published_on(track_id):
            for rejoining_id in rejoining[content.id]:
                place(rejoining_id)
            contents.append(content)
            for target_id in targets[content.id]:
                waiting_for[target_id].discard(content.id)
                if not waiting_for[target_id]:
                    place(target_id)

    walk(None)
    for track_id in sorted(entered):
        place(track_id)
    return contents, placed


def _item(content: CourseContent, course_title: str, reached: dict[int, int]) -> serializers.CompletionFunnelItem:
    return serializers.CompletionFunnelItem(
        course_content_id=content.id,
        course_id=content.course_id,
        course_title=course_title,
        title=content.title,
        priority=content.priority,
        type=content.type,
        learners_reached=reached.get(content.id, 0),
    )
