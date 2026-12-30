import enum
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from django_email_learning.models import (
    AssignmentSubmission,
    ContentDelivery,
    CourseContentType,
    DeliverySchedule,
    DeliveryStatus,
    Enrollment,
    EnrollmentStatus,
    GateUnlock,
    waiting_gate_delivery,
)
from django_email_learning.platform.api.serializers.assignments import ReviewResult
from django_email_learning.platform.api.serializers.common import (
    CourseSummaryResponse,
    EnrollmentSummaryResponse,
    LearnerResponse,
)


class CreateEnrollmentRequest(BaseModel):
    learner_email: str = Field(min_length=1, examples=["user@example.com"])


class EventType(enum.StrEnum):
    REGISTERED = "registered"
    VERIFIED = "verified"
    DEACTIVATED = "deactivated"
    QUIZ_SUBMITED = "quiz_submitted"
    ASSIGNMENT_SUBMITTED = "assignment_submitted"
    ASSIGNMENT_REVIEWED = "assignment_reviewed"
    CONTENT_SENT = "content_sent"
    EMAIL_OPENED = "email_opened"
    REMINDER_SENT = "reminder_sent"
    COURSE_COMPLETED = "course_completed"
    GATE_UNLOCKED = "gate_unlocked"
    ENROLLMENT_CONFIRMED = "enrollment_confirmed"
    ENROLLMENT_EMAIL_OPENED = "enrollment_email_opened"
    ENROLLMENT_REMINDER_SENT = "enrollment_reminder_sent"
    ENROLLMENT_REMINDER_OPENED = "enrollment_reminder_opened"


class DeactivatedEvent(BaseModel):
    type: Literal[EventType.DEACTIVATED] = Field(default=EventType.DEACTIVATED, exclude=True)
    reason: str


class QuizSubmitedEvent(BaseModel):
    type: Literal[EventType.QUIZ_SUBMITED] = Field(default=EventType.QUIZ_SUBMITED, exclude=True)
    quiz_id: int
    quiz_title: str
    score: int
    is_passed: bool
    attempt_number: int
    is_practice: bool


class AssignmentSubmitedEvent(BaseModel):
    type: Literal[EventType.ASSIGNMENT_SUBMITTED] = Field(default=EventType.ASSIGNMENT_SUBMITTED, exclude=True)
    assignment_id: int
    assignment_title: str


class AssignmentReviewdEvent(BaseModel):
    type: Literal[EventType.ASSIGNMENT_REVIEWED] = Field(default=EventType.ASSIGNMENT_REVIEWED, exclude=True)
    assignment_id: int
    assignment_title: str
    review_result: ReviewResult
    reviewed_by: str


class ReminderSentEvent(BaseModel):
    type: Literal[EventType.REMINDER_SENT] = Field(default=EventType.REMINDER_SENT, exclude=True)
    content_id: int
    content_title: str


class ContentSentEvent(BaseModel):
    type: Literal[EventType.CONTENT_SENT] = Field(default=EventType.CONTENT_SENT, exclude=True)
    course_content_id: int
    course_content_title: str
    course_content_type: str


class EmailOpenedEvent(BaseModel):
    type: Literal[EventType.EMAIL_OPENED] = Field(default=EventType.EMAIL_OPENED, exclude=True)
    course_content_id: int
    course_content_title: str
    course_content_type: str


class GateUnlockedEvent(BaseModel):
    type: Literal[EventType.GATE_UNLOCKED] = Field(default=EventType.GATE_UNLOCKED, exclude=True)
    course_content_id: int
    gate_title: str
    source: str
    unlocked_by: str | None = None


class EnrollmentConfirmedEvent(BaseModel):
    """The enrollment was let through its course's enrollment gate, rather than verified by the learner."""

    type: Literal[EventType.ENROLLMENT_CONFIRMED] = Field(default=EventType.ENROLLMENT_CONFIRMED, exclude=True)
    source: str
    confirmed_by: str | None = None


class EnrollmentEmailOpenedEvent(BaseModel):
    type: Literal[EventType.ENROLLMENT_EMAIL_OPENED] = Field(default=EventType.ENROLLMENT_EMAIL_OPENED, exclude=True)
    # `verification` for the built-in verification email, `enrollment` for a gated course's own.
    email: Literal["verification", "enrollment"]


class EnrollmentReminderSentEvent(BaseModel):
    type: Literal[EventType.ENROLLMENT_REMINDER_SENT] = Field(default=EventType.ENROLLMENT_REMINDER_SENT, exclude=True)
    # `verification` for the built-in verification reminder, `enrollment` for a gated course's own.
    email: Literal["verification", "enrollment"]


class EnrollmentReminderOpenedEvent(BaseModel):
    type: Literal[EventType.ENROLLMENT_REMINDER_OPENED] = Field(
        default=EventType.ENROLLMENT_REMINDER_OPENED, exclude=True
    )
    email: Literal["verification", "enrollment"]


class Event(BaseModel):
    type: EventType
    timestamp: datetime
    event_data: (
        DeactivatedEvent
        | QuizSubmitedEvent
        | ContentSentEvent
        | EmailOpenedEvent
        | AssignmentSubmitedEvent
        | AssignmentReviewdEvent
        | ReminderSentEvent
        | GateUnlockedEvent
        | EnrollmentConfirmedEvent
        | EnrollmentEmailOpenedEvent
        | EnrollmentReminderSentEvent
        | EnrollmentReminderOpenedEvent
        | None
    ) = Field(discriminator="type")  # REGISTERED, VERIFIED, COURSE_COMPLETED have no additional data


class NextDeliveryResponse(BaseModel):
    """The next content the learner is scheduled to receive on this enrollment."""

    delivery_schedule_id: int
    course_content_id: int
    course_content_title: str
    course_content_type: str
    scheduled_at: datetime


def _next_delivery(enrollment: Enrollment) -> NextDeliveryResponse | None:
    """The earliest still-scheduled delivery for `enrollment`, if any.

    Ordered by time, then id, matching the order the delivery job would reach
    them in, so this names the delivery a "send now" acts on.
    """
    schedule = (
        DeliverySchedule.objects.filter(
            delivery__enrollment=enrollment,
            status=DeliveryStatus.SCHEDULED,
        )
        .select_related("delivery__course_content")
        .order_by("time", "id")
        .first()
    )
    if schedule is None:
        return None

    course_content = schedule.delivery.course_content
    return NextDeliveryResponse(
        delivery_schedule_id=schedule.id,
        course_content_id=course_content.id,
        course_content_title=course_content.title,
        course_content_type=course_content.type,
        scheduled_at=schedule.time,
    )


class WaitingGateResponse(BaseModel):
    """The gate an enrollment is held at, waiting for it to be unlocked."""

    course_content_id: int
    title: str
    key: str
    since: datetime | None = None


def waiting_gate(enrollment: Enrollment) -> WaitingGateResponse | None:
    delivery = waiting_gate_delivery(enrollment)
    if delivery is None or delivery.course_content.gate is None:
        return None
    reached = (
        delivery.delivery_schedules.filter(status=DeliveryStatus.DELIVERED)  # type: ignore[attr-defined]
        .order_by("-delivered_at")
        .values_list("delivered_at", flat=True)
        .first()
    )
    return WaitingGateResponse(
        course_content_id=delivery.course_content.id,
        title=delivery.course_content.gate.title,
        key=delivery.course_content.gate.key,
        since=reached,
    )


class PathStepResponse(BaseModel):
    """One content on the route a learner has taken through a course."""

    course_content_id: int
    title: str
    type: str
    track_id: int | None = None
    track_name: str | None = None
    status: str


def learner_path(enrollment: Enrollment) -> list[PathStepResponse]:
    """Every content `enrollment` has been sent or scheduled, in the order it reached them.

    A delivery is created as the learner reaches each content, so delivery order is the route
    they took - including the tracks a routing rule sent them down.
    """
    steps = []
    deliveries = (
        enrollment.content_deliveries.select_related(  # type: ignore[attr-defined]
            "course_content__track",
            "course_content__lesson",
            "course_content__quiz",
            "course_content__assignment",
            "course_content__decision",
            "course_content__gate",
        )
        .prefetch_related("delivery_schedules")
        .order_by("id")
    )
    waiting = waiting_gate_delivery(enrollment)
    unlocked_gates = set(GateUnlock.objects.filter(enrollment=enrollment).values_list("course_content_id", flat=True))
    for delivery in deliveries:
        statuses = {schedule.status for schedule in delivery.delivery_schedules.all()}
        if delivery.course_content_id in unlocked_gates and DeliveryStatus.DELIVERED not in statuses:
            # Unlocked before the learner got there, so they pass it without stopping.
            continue
        if waiting is not None and delivery.id == waiting.id:
            status = "waiting"
        elif DeliveryStatus.DELIVERED in statuses:
            status = "delivered"
        elif statuses & {DeliveryStatus.SCHEDULED, DeliveryStatus.PROCESSING}:
            status = "scheduled"
        else:
            status = "not_sent"
        content = delivery.course_content
        steps.append(
            PathStepResponse(
                course_content_id=content.id,
                title=content.title,
                type=content.type,
                track_id=content.track_id,
                track_name=content.track.name if content.track else None,
                status=status,
            )
        )
    return steps


class EnrollmentResponse(BaseModel):
    id: int
    learner: LearnerResponse
    course: CourseSummaryResponse
    status: EnrollmentStatus
    events: list[Event]
    next_delivery: NextDeliveryResponse | None = None
    waiting_at_gate: WaitingGateResponse | None = None
    path: list[PathStepResponse] = []
    has_branching: bool = False

    @staticmethod
    def from_django_model(enrollment: Enrollment) -> "EnrollmentResponse":
        events = [
            Event(
                type=EventType.REGISTERED,
                timestamp=enrollment.enrolled_at,
                event_data=None,
            )
        ]
        if enrollment.activated_at and enrollment.confirmation_source:
            events.append(
                Event(
                    type=EventType.ENROLLMENT_CONFIRMED,
                    timestamp=enrollment.activated_at,
                    event_data=EnrollmentConfirmedEvent(
                        source=enrollment.confirmation_source,
                        confirmed_by=enrollment.confirmed_by.get_username() if enrollment.confirmed_by else None,
                    ),
                )
            )
        elif enrollment.activated_at:
            events.append(
                Event(
                    type=EventType.VERIFIED,
                    timestamp=enrollment.activated_at,
                    event_data=None,
                )
            )
        if enrollment.enrollment_email_opened_at and enrollment.enrollment_email_type:
            events.append(
                Event(
                    type=EventType.ENROLLMENT_EMAIL_OPENED,
                    timestamp=enrollment.enrollment_email_opened_at,
                    event_data=EnrollmentEmailOpenedEvent(email=enrollment.enrollment_email_type),  # type: ignore[arg-type]
                )
            )
        if enrollment.enrollment_reminder_sent_at and enrollment.enrollment_reminder_type:
            events.append(
                Event(
                    type=EventType.ENROLLMENT_REMINDER_SENT,
                    timestamp=enrollment.enrollment_reminder_sent_at,
                    event_data=EnrollmentReminderSentEvent(email=enrollment.enrollment_reminder_type),  # type: ignore[arg-type]
                )
            )
            if enrollment.enrollment_reminder_opened_at:
                events.append(
                    Event(
                        type=EventType.ENROLLMENT_REMINDER_OPENED,
                        timestamp=enrollment.enrollment_reminder_opened_at,
                        event_data=EnrollmentReminderOpenedEvent(email=enrollment.enrollment_reminder_type),  # type: ignore[arg-type]
                    )
                )
        for delivery in enrollment.content_deliveries.all().order_by("id"):  # type: ignore[attr-defined]
            schedule_no = 0
            for schedule in delivery.delivery_schedules.filter(status=DeliveryStatus.DELIVERED):
                schedule_no += 1
                events.append(
                    Event(
                        type=EventType.CONTENT_SENT,
                        timestamp=schedule.delivered_at,  # type: ignore[arg-type]
                        event_data=ContentSentEvent(
                            course_content_id=delivery.course_content.id,
                            course_content_title=delivery.course_content.title,  # type: ignore[union-attr]
                            course_content_type=delivery.course_content.type,
                        ),
                    )
                )
                if delivery.course_content.type == CourseContentType.ASSIGNMENT:
                    if delivery.reminder_state == ContentDelivery.ReminderStatus.SENT and delivery.remind_at:
                        events.append(
                            Event(
                                type=EventType.REMINDER_SENT,
                                timestamp=delivery.remind_at,  # type: ignore[arg-type]
                                event_data=ReminderSentEvent(
                                    content_id=delivery.course_content.id,  # type: ignore[union-attr]
                                    content_title=delivery.course_content.title,  # type: ignore[union-attr]
                                ),
                            )
                        )
                    # Raises DoesNotExist, an AttributeError, until the learner submits.
                    submission = getattr(delivery, "assignment_submission", None)
                    if submission:
                        events.append(
                            Event(
                                type=EventType.ASSIGNMENT_SUBMITTED,
                                timestamp=submission.submitted_at,  # type: ignore[arg-type]
                                event_data=AssignmentSubmitedEvent(
                                    assignment_id=delivery.course_content.assignment.id,  # type: ignore[union-attr]
                                    assignment_title=delivery.course_content.assignment.title,  # type: ignore[union-attr]
                                ),
                            )
                        )
                        if (
                            submission.reviewed_at
                            and submission.status != AssignmentSubmission.SubmissionStatus.PENDING_REVIEW
                        ):
                            events.append(
                                Event(
                                    type=EventType.ASSIGNMENT_REVIEWED,
                                    timestamp=submission.reviewed_at,  # type: ignore[arg-type]
                                    event_data=AssignmentReviewdEvent(
                                        assignment_id=delivery.course_content.assignment.id,  # type: ignore[union-attr]
                                        assignment_title=delivery.course_content.assignment.title,  # type: ignore[union-attr]
                                        review_result=ReviewResult(submission.status),  # type: ignore[union-attr]
                                        reviewed_by=(
                                            submission.reviewer.display_name or submission.reviewer.user.email
                                            if submission.reviewer
                                            else "-"
                                        ),
                                    ),
                                )
                            )
                    # TODO:events for reminders and submissions for assignments

                if delivery.opened_at and schedule_no == 1:
                    events.append(
                        Event(
                            type=EventType.EMAIL_OPENED,
                            timestamp=delivery.opened_at,
                            event_data=EmailOpenedEvent(
                                course_content_id=delivery.course_content.id,  # type: ignore[union-attr]
                                course_content_title=delivery.course_content.title,  # type: ignore[union-attr]
                                course_content_type=delivery.course_content.type,
                            ),
                        )
                    )

                if delivery.course_content.type == CourseContentType.QUIZ:
                    if delivery.reminder_state == ContentDelivery.ReminderStatus.SENT and delivery.remind_at:
                        events.append(
                            Event(
                                type=EventType.REMINDER_SENT,
                                timestamp=delivery.remind_at,  # type: ignore[arg-type]
                                event_data=ReminderSentEvent(
                                    content_id=delivery.course_content.id,  # type: ignore[union-attr]
                                    content_title=delivery.course_content.title,  # type: ignore[union-attr]
                                ),
                            )
                        )
                    attempt_number = 0
                    quiz_attempts = delivery.quiz_submissions.all().order_by("submitted_at")
                    attempt = None
                    if (
                        delivery.course_content.quiz.is_blocking  # type: ignore[union-attr]
                        and delivery.course_content.limited_attempts
                    ):
                        if schedule_no == 1:
                            attempts = [quiz_attempts.first()]
                            attempt_number = 1
                        elif schedule_no > 1:
                            attempt_number = schedule_no
                            attempts = list(quiz_attempts[1:])
                    else:
                        attempt_number = 1
                        attempts = list(quiz_attempts)
                    if attempts:
                        for attempt in [i for i in attempts if i is not None]:  # type: ignore[union-attr]
                            events.append(
                                Event(
                                    type=EventType.QUIZ_SUBMITED,
                                    timestamp=attempt.submitted_at,
                                    event_data=QuizSubmitedEvent(
                                        quiz_id=delivery.course_content.quiz.id,  # type: ignore[union-attr]
                                        quiz_title=delivery.course_content.quiz.title,  # type: ignore[union-attr]
                                        score=attempt.score,
                                        is_passed=attempt.is_passed,
                                        attempt_number=attempt_number,
                                        is_practice=delivery.course_content.quiz.is_blocking  # type: ignore[union-attr]
                                        is False,  # type: ignore[union-attr]
                                    ),
                                )
                            )
                            attempt_number += 1
        for unlock in GateUnlock.objects.filter(enrollment=enrollment).select_related(
            "course_content__gate", "unlocked_by"
        ):
            events.append(
                Event(
                    type=EventType.GATE_UNLOCKED,
                    timestamp=unlock.unlocked_at,
                    event_data=GateUnlockedEvent(
                        course_content_id=unlock.course_content_id,
                        gate_title=unlock.course_content.title,
                        source=unlock.source,
                        unlocked_by=unlock.unlocked_by.get_username() if unlock.unlocked_by else None,
                    ),
                )
            )
        if enrollment.status == EnrollmentStatus.COMPLETED and enrollment.final_state_at:
            events.append(
                Event(
                    type=EventType.COURSE_COMPLETED,
                    timestamp=enrollment.final_state_at,
                    event_data=None,
                )
            )
        elif enrollment.status == EnrollmentStatus.DEACTIVATED and enrollment.final_state_at:
            events.append(
                Event(
                    type=EventType.DEACTIVATED,
                    timestamp=enrollment.final_state_at,
                    event_data=DeactivatedEvent(reason=enrollment.deactivation_reason),  # type: ignore[arg-type]
                )
            )

        events.sort(key=lambda e: e.timestamp)

        return EnrollmentResponse.model_validate(
            {
                "id": enrollment.id,
                "learner": enrollment.learner,
                "course": enrollment.course,
                "status": enrollment.status,
                "events": events,
                "next_delivery": _next_delivery(enrollment),
                "waiting_at_gate": waiting_gate(enrollment),
            }
        )


class LearnerDetailResponse(BaseModel):
    id: int
    email: str
    enrollments: list[EnrollmentSummaryResponse]

    model_config = ConfigDict(from_attributes=True)
