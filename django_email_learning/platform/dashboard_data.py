"""What the platform dashboard reports about an organization, beyond plain totals."""

from datetime import timedelta
from typing import Any, Dict, List

from django.db.models import Count, Exists, Min, OuterRef, Q
from django.utils import timezone
from django.utils.timesince import timesince
from django.utils.translation import gettext as _, ngettext

from django_email_learning.models import AssignmentSubmission, Course, CourseContent, Enrollment, EnrollmentStatus

MAX_TASKS_PER_KIND = 3
MAX_COURSES = 5

# Most learners confirm within a day or never. Outside this window an unconfirmed
# enrollment isn't something to act on, and would keep the list from ever emptying.
UNCONFIRMED_AFTER = timedelta(days=1)
UNCONFIRMED_UNTIL = timedelta(days=30)


def _courses_with_progress(organization_id: str) -> Any:
    published_content = CourseContent.objects.filter(course=OuterRef("pk"), track__isnull=True, is_published=True)
    return Course.objects.filter(organization_id=organization_id).annotate(
        has_content=Exists(published_content),
        learners=Count("enrollments"),
        finished=Count("enrollments", filter=Q(enrollments__status=EnrollmentStatus.COMPLETED)),
    )


def review_tasks(organization_id: str) -> List[Dict[str, Any]]:
    pending = (
        AssignmentSubmission.objects.filter(
            status=AssignmentSubmission.SubmissionStatus.PENDING_REVIEW,
            delivery__enrollment__course__organization_id=organization_id,
        )
        .values("delivery__enrollment__course_id", "delivery__enrollment__course__title")
        .annotate(count=Count("id"), oldest=Min("submitted_at"))
        .order_by("oldest")
    )
    return [
        {
            "kind": "review",
            "courseId": row["delivery__enrollment__course_id"],
            "title": ngettext(
                "%(count)d assignment is waiting for review",
                "%(count)d assignments are waiting for review",
                row["count"],
            )
            % {"count": row["count"]},
            "description": _("%(course)s. The oldest arrived %(age)s ago.")
            % {"course": row["delivery__enrollment__course__title"], "age": timesince(row["oldest"], depth=1)},
        }
        for row in pending[:MAX_TASKS_PER_KIND]
    ]


def unconfirmed_learner_tasks(organization_id: str) -> List[Dict[str, Any]]:
    now = timezone.now()
    count = (
        Enrollment.objects.filter(
            course__organization_id=organization_id,
            status=EnrollmentStatus.UNVERIFIED,
            enrolled_at__lte=now - UNCONFIRMED_AFTER,
            enrolled_at__gte=now - UNCONFIRMED_UNTIL,
        )
        .values("learner_id")
        .distinct()
        .count()
    )
    if not count:
        return []
    return [
        {
            "kind": "unconfirmed",
            "title": ngettext(
                "%(count)d learner hasn't confirmed their enrollment",
                "%(count)d learners haven't confirmed their enrollment",
                count,
            )
            % {"count": count},
            "description": _("From the last 30 days. They get no lessons until they confirm."),
        }
    ]


def ready_course_tasks(organization_id: str) -> List[Dict[str, Any]]:
    """Courses that only need enabling. One that has had learners was closed on purpose."""
    courses = _courses_with_progress(organization_id).filter(enabled=False, has_content=True, learners=0)
    return [
        {
            "kind": "ready_course",
            "courseId": course.id,
            "title": _("%(course)s is ready to enable") % {"course": course.title},
            "description": _("It has published content, but learners can't enroll yet."),
        }
        for course in courses.order_by("-id")[:MAX_TASKS_PER_KIND]
    ]


def _next_step(course: Any) -> str | None:
    """What the course needs before it can have learners, or None once it has had one."""
    if course.learners:
        return None
    if not course.has_content:
        return "content"
    return "enrollment" if course.enabled else "open"


def course_progress(organization_id: str) -> List[Dict[str, Any]]:
    return [
        {
            "id": course.id,
            "title": course.title,
            "enabled": course.enabled,
            "learners": course.learners,
            "finished": course.finished,
            "nextStep": _next_step(course),
        }
        for course in _courses_with_progress(organization_id).order_by("-id")[:MAX_COURSES]
    ]
