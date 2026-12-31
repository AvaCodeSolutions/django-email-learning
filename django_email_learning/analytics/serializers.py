from typing import Optional

from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Shared
# ---------------------------------------------------------------------------


class PeriodCount(BaseModel):
    period: str
    count: int


class CourseStatusCount(BaseModel):
    course_id: int
    course_title: str
    status: str
    count: int


# ---------------------------------------------------------------------------
# Chart responses
# ---------------------------------------------------------------------------


class EnrollmentsOverTimeResponse(BaseModel):
    data: list[PeriodCount]


class EnrollmentStatusBreakdownResponse(BaseModel):
    data: list[CourseStatusCount]


class CompletionFunnelItem(BaseModel):
    course_content_id: int
    course_id: int
    course_title: str
    title: str
    priority: int
    type: str
    learners_reached: int


class RouteFunnel(BaseModel):
    track_ids: list[int]
    track_names: list[str]
    learners: int
    data: list[CompletionFunnelItem]


class CourseRouteFunnel(BaseModel):
    course_id: int
    course_title: str
    before_branch: list[CompletionFunnelItem]
    routes: list[RouteFunnel]
    other_routes: int
    other_routes_learners: int


class CompletionFunnelResponse(BaseModel):
    data: list[CompletionFunnelItem]
    branching_courses: list[CourseRouteFunnel]


class AverageProgressItem(BaseModel):
    course_id: int
    course_title: str
    average_progress: float
    active_enrollments: int


class AverageProgressResponse(BaseModel):
    data: list[AverageProgressItem]


class TimeToCompleteItem(BaseModel):
    course_id: int
    course_title: str
    completion_days: list[float]
    average_days: Optional[float]
    total_completions: int


class TimeToCompleteResponse(BaseModel):
    data: list[TimeToCompleteItem]


class EmailDeliveryOverTimeResponse(BaseModel):
    data: list[PeriodCount]


class EmailDeliveryStatusBreakdownResponse(BaseModel):
    data: list[CourseStatusCount]


class EmailOpenRateItem(BaseModel):
    course_id: int
    course_title: str
    total_delivered: int
    total_opened: int
    open_rate: float


class EmailOpenRateResponse(BaseModel):
    data: list[EmailOpenRateItem]


class TrackBreakdownItem(BaseModel):
    track_id: int
    name: str
    parent_track_id: int | None = None
    routed: int
    finished: int
    still_on_track: int
    left_course: int


class TrackBreakdownResponse(BaseModel):
    data: list[TrackBreakdownItem]
