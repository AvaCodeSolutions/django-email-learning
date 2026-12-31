import enum
from decimal import Decimal
from typing import Any, Callable, Optional

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import get_language_info
from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator, model_validator

from django_email_learning.models import (
    MAX_CERTIFICATE_FIELDS,
    Answer,
    CertificateField,
    Course,
    CourseContent,
    CourseContentType,
    CourseInstructor,
    DecisionOption,
    DecisionPoint,
    EnrollmentConfirmation,
    FromEmailType,
    Gate,
    ImapConnection,
    Lesson,
    Newsletter,
    Organization,
    OrganizationUser,
    Question,
    Quiz,
    domain_wide_email_enabled,
)
from django_email_learning.models.validators import validate_safe_name
from django_email_learning.platform.api.serializers.assignments import (
    AssignmentCreate,
    AssignmentResponse,
    AssignmentUpdate,
)
from django_email_learning.platform.api.serializers.common import (
    InstructorResponse,
)
from django_email_learning.platform.api.serializers.decisions import (
    DecisionCreate,
    DecisionPointResponse,
    DecisionUpdate,
)
from django_email_learning.platform.api.serializers.gates import (
    GATE_KEY_PATTERN,
    GateCreate,
    GateResponse,
    GateUpdate,
)
from django_email_learning.platform.api.serializers.lessons import (
    LessonCreate,
    LessonResponse,
    LessonUpdate,
)
from django_email_learning.platform.api.serializers.quizzes import (
    QuizCreate,
    QuizResponse,
    UpdateQuiz,
)
from django_email_learning.services import enrollment_emails
from django_email_learning.services.email_sender_service import email_sender_service
from django_email_learning.services.sanitize import sanitize_rich_text, strip_html

# Fields of UpdateCourseRequest where an explicit null puts back the built-in default.
COURSE_EMAIL_FIELDS = (
    "enrollment_email_subject",
    "enrollment_email_body",
    "enrollment_reminder_subject",
    "enrollment_reminder_body",
    "welcome_email_subject",
    "welcome_email_body",
)

# Fields of UpdateCourseRequest where an explicit null clears the course's price.
COURSE_PRICE_FIELDS = ("price", "price_currency", "price_subtitle")

CURRENCY_PATTERN = r"^[A-Z]{3}$"


class Identifier(BaseModel):
    id: int


class PeriodType(enum.StrEnum):
    HOURS = "hours"
    DAYS = "days"


class WaitingPeriod(BaseModel):
    period: int = Field(gt=0, examples=[7])
    type: PeriodType

    def to_seconds(self) -> int:
        if self.type == PeriodType.HOURS:
            return self.period * 3600
        elif self.type == PeriodType.DAYS:
            return self.period * 86400
        else:
            raise ValueError(f"Unsupported period type: {self.type}")

    @classmethod
    def from_seconds(cls, seconds: int) -> "WaitingPeriod":
        if seconds % 86400 == 0:
            return cls(period=seconds // 86400, type=PeriodType.DAYS)
        elif seconds % 3600 == 0:
            return cls(period=seconds // 3600, type=PeriodType.HOURS)
        else:
            raise ValueError(f"Cannot convert {seconds} seconds to a valid WaitingPeriod.")


class CertificateFieldModel(BaseModel):
    """One label/value pair printed on the certificates this course issues."""

    label: str = Field(min_length=1, max_length=50, examples=["CPD Points"])
    value: str = Field(min_length=1, max_length=100, examples=["5"])

    @field_validator("label", "value")
    @classmethod
    def validate_safe_text(cls, value: str) -> str:
        """Both halves go verbatim onto a public certificate page, so they are held to the
        same rules as a course title rather than being HTML-escaped into "Tom &amp; Jerry".
        """
        stripped = value.strip()
        if not stripped:
            raise ValueError("A certificate field needs both a label and a value.")
        try:
            validate_safe_name(stripped)
        except DjangoValidationError as e:
            raise ValueError("; ".join(e.messages))
        return stripped


def _replace_certificate_fields(course: Course, fields: list[CertificateFieldModel]) -> None:
    """Rewrite the course's certificate fields to exactly ``fields``, in the order given."""
    course.certificate_fields.all().delete()
    for order, field in enumerate(fields, start=1):
        CertificateField.objects.create(course=course, label=field.label, value=field.value, order=order)


class CreateCourseRequest(BaseModel):
    title: str = Field(min_length=1, examples=["Introduction to Python"])
    slug: str = Field(
        min_length=1,
        examples=["intro-to-python"],
        description="A short label for the course, used in URLs or email interactive actions. "
        "You can not edit it later.",
    )
    description: Optional[str] = Field(None, max_length=1000, examples=["A beginner's course on Python programming."])
    imap_connection_id: Optional[int] = Field(None, examples=[1])
    newsletter_id: Optional[int] = Field(None, examples=[1])
    image: Optional[str] = Field(None, examples=["/path/to/course_image.png"])
    language: str = Field(min_length=2, max_length=10, examples=["en"])
    target_audience: Optional[str] = Field(None, examples=["Beginners with no prior programming experience."])
    external_references: Optional[list[dict[str, str]]] = Field(
        None,
        examples=[
            [
                {
                    "name": "GitHub Repository",
                    "url": "https://github.com/AvaCodeSolutions/django-email-learning",
                },
                {
                    "name": "Documentation",
                    "url": "https://django-email-learning.readthedocs.io/",
                },
            ]
        ],
    )
    is_public: bool = Field(default=True, examples=[True])
    price: Optional[Decimal] = Field(
        None, ge=0, max_digits=10, decimal_places=2, examples=["49.99"], description="Leave empty to show no price."
    )
    price_currency: Optional[str] = Field(
        None, pattern=CURRENCY_PATTERN, examples=["USD"], description="ISO 4217 currency code; required with a price."
    )
    price_subtitle: Optional[str] = Field(
        None,
        max_length=200,
        examples=["Free for the first 3 lessons"],
        description="Shown under the price, to tell learners what it covers or when it applies.",
    )
    send_certificate: bool = Field(default=True, examples=[True])
    certificate_fields: Optional[list[CertificateFieldModel]] = Field(
        None,
        max_length=MAX_CERTIFICATE_FIELDS,
        examples=[[{"label": "CPD Points", "value": "5"}]],
        description="Up to four label/value pairs printed on the certificates this course issues.",
    )
    show_organization_footer: bool = Field(default=False, examples=[False])
    from_email_type: str = Field(
        default=FromEmailType.PLATFORM_DEFAULT.value,
        examples=[FromEmailType.PLATFORM_DEFAULT.value],
    )
    instructors: Optional[list[int]] = Field(
        None,
        examples=[[1, 2, 3]],
        description="List of organization user IDs to be assigned as instructors for this course.",
    )

    @field_validator("description", "target_audience", "price_subtitle")
    @classmethod
    def strip_html_markup(cls, value: Optional[str]) -> Optional[str]:
        return strip_html(value) if value else value

    @field_validator("from_email_type")
    @classmethod
    def validate_from_email_type(cls, value: str) -> str:
        if value not in FromEmailType:
            raise ValueError(f"Invalid from_email_type: {value}")
        return value

    def to_django_model(self, organization_id: int) -> Course:
        organization = Organization.objects.get(id=organization_id)
        if not organization:
            raise ValueError(f"Organization with id {organization_id} does not exist.")
        imap_connection = None
        if self.imap_connection_id:
            try:
                imap_connection = ImapConnection.objects.get(id=self.imap_connection_id, organization=organization)
            except ImapConnection.DoesNotExist:
                raise ValueError(f"ImapConnection with id {self.imap_connection_id} does not exist.")
            imap_connection = ImapConnection.objects.get(id=self.imap_connection_id, organization=organization)
        course = Course(
            title=self.title,
            slug=self.slug,
            description=self.description,
            organization=organization,
            language=self.language,
            is_public=self.is_public,
            price=self.price,
            price_currency=self.price_currency or "",
            price_subtitle=self.price_subtitle or "",
            send_certificate=self.send_certificate,
            show_organization_footer=self.show_organization_footer,
            from_email_type=self.from_email_type,
        )
        if imap_connection:
            course.imap_connection = imap_connection
        if self.newsletter_id:
            try:
                course.newsletter = Newsletter.objects.get(id=self.newsletter_id, organization=organization)
            except Newsletter.DoesNotExist:
                raise ValueError(f"Newsletter with id {self.newsletter_id} does not exist.")
        if self.instructors:
            course.save()  # Save course before adding instructors
            for instructor_id in self.instructors:
                try:
                    org_user = OrganizationUser.objects.get(id=instructor_id, organization=organization)
                except OrganizationUser.DoesNotExist:
                    raise ValueError(
                        f"OrganizationUser with id {instructor_id} does not exist in organization {organization.name}."
                    )
                if not org_user.can_act_as_instructor():
                    raise ValueError(f"OrganizationUser with id {instructor_id} does not have instructor role.")
                CourseInstructor.objects.create(course=course, org_user=org_user)
        if self.image:
            course.replace_image(self.image)
        if self.target_audience:
            course.target_audience = self.target_audience
        if self.external_references:
            course.save()  # Save course before adding external references
            for ref in self.external_references:
                course.external_references.create(name=ref["name"], url=ref["url"])
        if self.certificate_fields:
            course.save()  # Save course before adding certificate fields
            _replace_certificate_fields(course, self.certificate_fields)
        return course


class UpdateCourseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Optional[str] = Field(None, min_length=1, examples=["Introduction to Python"])
    description: Optional[str] = Field(None, max_length=1000, examples=["A beginner's course on Python programming."])
    imap_connection_id: Optional[int] = Field(None, examples=[1])
    newsletter_id: Optional[int] = Field(None, examples=[1])
    enabled: Optional[bool] = Field(None, examples=[True])
    reset_imap_connection: Optional[bool] = Field(None, examples=[False])
    reset_newsletter: Optional[bool] = Field(None, examples=[False])
    image: Optional[str] = Field(None, examples=["/path/to/course_image.png"])
    language: Optional[str] = Field(None, min_length=2, max_length=10, examples=["en"])
    target_audience: Optional[str] = Field(None, examples=["Beginners with no prior programming experience."])
    external_references: Optional[list[dict[str, str]]] = Field(
        None,
        examples=[
            [
                {
                    "name": "GitHub Repository",
                    "url": "https://github.com/AvaCodeSolutions/django-email-learning",
                },
                {
                    "name": "Documentation",
                    "url": "https://django-email-learning.readthedocs.io/",
                },
            ]
        ],
    )
    is_public: Optional[bool] = Field(None, examples=[True])
    # For the three below, sending null clears them.
    price: Optional[Decimal] = Field(
        None, ge=0, max_digits=10, decimal_places=2, examples=["49.99"], description="Leave empty to show no price."
    )
    price_currency: Optional[str] = Field(
        None, pattern=CURRENCY_PATTERN, examples=["USD"], description="ISO 4217 currency code; required with a price."
    )
    price_subtitle: Optional[str] = Field(
        None,
        max_length=200,
        examples=["Free for the first 3 lessons"],
        description="Shown under the price, to tell learners what it covers or when it applies.",
    )
    send_certificate: Optional[bool] = Field(None, examples=[True])
    certificate_fields: Optional[list[CertificateFieldModel]] = Field(
        None,
        max_length=MAX_CERTIFICATE_FIELDS,
        examples=[[{"label": "CPD Points", "value": "5"}]],
        description="Replaces the course's certificate fields with exactly this list; [] clears them.",
    )
    show_organization_footer: Optional[bool] = Field(None, examples=[False])
    from_email_type: Optional[str] = Field(None, examples=[FromEmailType.PLATFORM_DEFAULT.value])
    instructors: Optional[list[int]] = Field(None, examples=[1, 2, 3])
    enrollment_confirmation: Optional[EnrollmentConfirmation] = Field(
        None,
        examples=[EnrollmentConfirmation.GATE.value],
        description="`link`: learners confirm by email link. `gate`: the unlock API or an admin confirms.",
    )
    enrollment_gate_key: Optional[str] = Field(
        None, min_length=1, max_length=100, pattern=GATE_KEY_PATTERN, examples=["payment"]
    )
    # For the four below, sending null puts the built-in default back.
    enrollment_email_subject: Optional[str] = Field(None, max_length=200)
    enrollment_email_body: Optional[str] = None
    enrollment_reminder_enabled: Optional[bool] = Field(
        None, description="Remind gated enrollments still unconfirmed. Courses confirmed by link always remind."
    )
    enrollment_reminder_subject: Optional[str] = Field(None, max_length=200)
    enrollment_reminder_body: Optional[str] = None
    welcome_email_subject: Optional[str] = Field(None, max_length=200)
    welcome_email_body: Optional[str] = None

    @field_validator(
        "description",
        "target_audience",
        "price_subtitle",
        "enrollment_email_subject",
        "enrollment_reminder_subject",
        "welcome_email_subject",
    )
    @classmethod
    def strip_html_markup(cls, value: Optional[str]) -> Optional[str]:
        return strip_html(value) if value else value

    @field_validator("enrollment_email_body", "enrollment_reminder_body", "welcome_email_body")
    @classmethod
    def sanitize_email_body(cls, value: Optional[str]) -> Optional[str]:
        return sanitize_rich_text(value) if value else value

    @field_validator("from_email_type")
    @classmethod
    def validate_from_email_type(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in FromEmailType:
            raise ValueError(f"Invalid from_email_type: {value}")
        return value

    def to_django_model(self, course_id: int, organization_id: int) -> Course:
        try:
            course = Course.objects.get(id=course_id, organization_id=organization_id)
        except Course.DoesNotExist:
            raise ValueError(f"Course with id {course_id} does not exist.")
        if self.reset_imap_connection and self.imap_connection_id is not None:
            raise ValueError("Cannot set imap_connection_id when reset_imap_connection is True.")

        if self.title is not None:
            course.title = self.title
        if self.description is not None:
            course.description = self.description
        if self.imap_connection_id is not None:
            try:
                course.imap_connection = ImapConnection.objects.get(
                    id=self.imap_connection_id, organization_id=organization_id
                )
            except ImapConnection.DoesNotExist:
                raise ValueError(f"ImapConnection with id {self.imap_connection_id} does not exist.")
        if self.enabled is not None:
            if self.enabled and not course.has_published_content:
                raise ValueError("Cannot enable a course that has no published content.")
            course.enabled = self.enabled
        if self.reset_imap_connection:
            course.imap_connection = None
        if self.newsletter_id is not None:
            try:
                course.newsletter = Newsletter.objects.get(id=self.newsletter_id, organization_id=organization_id)
            except Newsletter.DoesNotExist:
                raise ValueError(f"Newsletter with id {self.newsletter_id} does not exist.")
        if self.reset_newsletter:
            course.newsletter = None
        if self.image is not None:
            if self.image != "SKIP":
                course.replace_image(self.image)
        if not self.image:
            course.image = None
        if self.language is not None:
            course.language = self.language
        if self.target_audience is not None:
            course.target_audience = self.target_audience
        if self.external_references is not None:
            course.save()  # Save course before adding external references
            course.external_references.all().delete()
            for ref in self.external_references:
                course.external_references.create(name=ref["name"], url=ref["url"])
        if self.is_public is not None:
            course.is_public = self.is_public
        for field in COURSE_PRICE_FIELDS:
            if field in self.model_fields_set:
                value = getattr(self, field)
                setattr(course, field, value if value is not None or field == "price" else "")
        if self.send_certificate is not None:
            course.send_certificate = self.send_certificate
        if self.certificate_fields is not None:
            course.save()  # Save course before replacing certificate fields
            _replace_certificate_fields(course, self.certificate_fields)
        if self.show_organization_footer is not None:
            course.show_organization_footer = self.show_organization_footer
        if self.from_email_type is not None:
            course.from_email_type = self.from_email_type
        if self.instructors is not None:
            instructors_to_remove = course.instructors.exclude(org_user_id__in=self.instructors)
            for instructor in instructors_to_remove:
                instructor.delete()
            instructors_to_add = set(self.instructors) - set(course.instructors.values_list("org_user_id", flat=True))
            for instructor_id in instructors_to_add:
                try:
                    org_user = OrganizationUser.objects.get(id=instructor_id, organization=course.organization)
                except OrganizationUser.DoesNotExist:
                    raise ValueError(
                        f"OrganizationUser with id {instructor_id} does not exist"
                        f" in organization {course.organization.name}."
                    )
                if not org_user.can_act_as_instructor():
                    raise ValueError(f"OrganizationUser with id {instructor_id} does not have instructor role.")
                CourseInstructor.objects.create(course=course, org_user=org_user)
        if self.enrollment_confirmation is not None:
            course.enrollment_confirmation = self.enrollment_confirmation.value
        if self.enrollment_gate_key is not None:
            course.enrollment_gate_key = self.enrollment_gate_key
        if self.enrollment_reminder_enabled is not None:
            course.enrollment_reminder_enabled = self.enrollment_reminder_enabled
        for field in COURSE_EMAIL_FIELDS:
            if field in self.model_fields_set:
                setattr(course, field, getattr(self, field))
        return course


class CourseResponse(BaseModel):
    id: int
    title: str
    slug: str
    description: Optional[str] = Field(None, max_length=1000)
    organization_id: int
    imap_connection_id: Optional[int]
    newsletter_id: Optional[int] = None
    enabled: bool
    enrollments_count: dict[str, int]
    image: Optional[str] = None
    image_path: Optional[str] = None
    language: str
    is_rtl: bool = False
    target_audience: Optional[str] = None
    external_references: Optional[list[dict[str, str]]] = None
    is_public: bool
    price: Optional[str] = None
    price_currency: str = ""
    price_subtitle: str = ""
    send_certificate: bool
    certificate_fields: list[CertificateFieldModel] = []
    show_organization_footer: bool
    from_email_type: str
    platform_from_email: str
    organization_from_email_preview: str
    domain_wide_email_enabled: bool
    instructors: Optional[list[InstructorResponse]] = None
    enrollment_confirmation: str = EnrollmentConfirmation.LINK.value
    enrollment_gate_key: str = ""
    # The emails as they are sent: the course's own text, or the default while it has none.
    enrollment_email_subject: str = ""
    enrollment_email_body: str = ""
    enrollment_email_customized: bool = False
    enrollment_reminder_enabled: bool = False
    enrollment_reminder_subject: str = ""
    enrollment_reminder_body: str = ""
    enrollment_reminder_customized: bool = False
    welcome_email_subject: str = ""
    welcome_email_body: str = ""
    welcome_email_customized: bool = False
    # What a null puts back, so an editor can offer to restore it before saving.
    default_enrollment_email_subject: str = ""
    default_enrollment_email_body: str = ""
    default_enrollment_reminder_subject: str = ""
    default_enrollment_reminder_body: str = ""
    default_welcome_email_subject: str = ""
    default_welcome_email_body: str = ""

    model_config = ConfigDict(from_attributes=True)

    @staticmethod
    def from_django_model(course: Course, abs_url_builder: Callable) -> "CourseResponse":
        language_info = get_language_info(course.language)
        return CourseResponse.model_validate(
            {
                "id": course.id,
                "title": course.title,
                "slug": course.slug,
                "description": course.description,
                "organization_id": course.organization.id,
                "imap_connection_id": course.imap_connection.id if course.imap_connection else None,
                "newsletter_id": course.newsletter_id,
                "enabled": course.enabled,
                "enrollments_count": course.enrollments_count,
                "image": abs_url_builder(course.image.url) if course.image else None,
                "image_path": course.image.name if course.image else None,
                "language": course.language,
                "is_rtl": language_info["bidi"],
                "target_audience": course.target_audience,
                "external_references": [{"name": ref.name, "url": ref.url} for ref in course.external_references.all()]
                if course.external_references.exists()
                else None,
                "is_public": course.is_public,
                "price": f"{course.price:.2f}" if course.price is not None else None,
                "price_currency": course.price_currency,
                "price_subtitle": course.price_subtitle,
                "send_certificate": course.send_certificate,
                "certificate_fields": [
                    {"label": field.label, "value": field.value} for field in course.certificate_fields.all()
                ],
                "show_organization_footer": course.show_organization_footer,
                "from_email_type": course.from_email_type,
                "platform_from_email": email_sender_service.from_email,
                "organization_from_email_preview": course.organization_from_email,
                "domain_wide_email_enabled": domain_wide_email_enabled(),
                "instructors": [
                    InstructorResponse(
                        id=instructor.org_user_id,
                        display_name=instructor.org_user.display_name or instructor.org_user.user.email,
                        photo=instructor.org_user.photo.name if instructor.org_user.photo else None,
                    )
                    for instructor in course.instructors.all()
                ],
                "enrollment_confirmation": course.enrollment_confirmation,
                "enrollment_gate_key": course.enrollment_gate_key,
                "enrollment_email_subject": enrollment_emails.enrollment_email_subject(course),
                "enrollment_email_body": enrollment_emails.enrollment_email_body(course),
                "enrollment_email_customized": course.enrollment_email_subject is not None
                or course.enrollment_email_body is not None,
                "enrollment_reminder_enabled": course.enrollment_reminder_enabled,
                "enrollment_reminder_subject": enrollment_emails.enrollment_reminder_subject(course),
                "enrollment_reminder_body": enrollment_emails.enrollment_reminder_body(course),
                "enrollment_reminder_customized": course.enrollment_reminder_subject is not None
                or course.enrollment_reminder_body is not None,
                "welcome_email_subject": enrollment_emails.welcome_email_subject(course),
                "welcome_email_body": enrollment_emails.welcome_email_body(course),
                "welcome_email_customized": course.welcome_email_subject is not None
                or course.welcome_email_body is not None,
                "default_enrollment_email_subject": enrollment_emails.default_enrollment_email_subject(course),
                "default_enrollment_email_body": enrollment_emails.default_enrollment_email_body(course),
                "default_enrollment_reminder_subject": enrollment_emails.default_enrollment_reminder_subject(course),
                "default_enrollment_reminder_body": enrollment_emails.default_enrollment_reminder_body(course),
                "default_welcome_email_subject": enrollment_emails.default_welcome_email_subject(course),
                "default_welcome_email_body": enrollment_emails.default_welcome_email_body(course),
            }
        )


class CreateCourseContentRequest(BaseModel):
    priority: int | None = Field(gt=0, examples=[1], default=None)
    waiting_period: WaitingPeriod
    content: LessonCreate | QuizCreate | AssignmentCreate | DecisionCreate | GateCreate = Field(discriminator="type")
    # Empty puts the new content on the main spine.
    track_id: Optional[int] = None

    @property
    def required_priority(self) -> int:
        if self.priority is not None:
            return self.priority
        else:
            raise ValueError("Priority must be set before converting to Django model.")

    def to_django_model(self, course: Course) -> CourseContent:
        lesson = None
        quiz = None
        assignment = None
        decision = None
        gate = None
        if isinstance(self.content, LessonCreate):
            lesson = Lesson(
                title=self.content.title,
                content=self.content.content,
            )
            lesson.save()
            content_type = CourseContentType.LESSON

        elif isinstance(self.content, AssignmentCreate):
            from django_email_learning.models import Assignment

            assignment = Assignment(
                title=self.content.title,
                description=self.content.description,
                is_blocking=self.content.is_blocking,  # type: ignore[misc]
                deadline_days=self.content.deadline_days,  # type: ignore[misc]
                requires_text_submission=self.content.requires_text_submission,  # type: ignore[misc]
                requires_file_submission=self.content.requires_file_submission,  # type: ignore[misc]
                reminder_interval_days=self.content.reminder_interval_days,  # type: ignore[misc]
            )
            assignment.save()
            content_type = CourseContentType.ASSIGNMENT

        elif isinstance(self.content, QuizCreate):
            quiz = Quiz(
                title=self.content.title,
                required_score=self.content.required_score,
                selection_strategy=self.content.selection_strategy.value,  # type: ignore[misc]
                deadline_days=self.content.deadline_days,  # type: ignore[misc]
                limited_attempts=self.content.limited_attempts,  # type: ignore[misc]
                is_blocking=self.content.is_blocking,  # type: ignore[misc]
                reminder_interval_days=self.content.reminder_interval_days,  # type: ignore[misc]
            )
            quiz.save()
            for question_data in self.content.questions:
                question = Question(
                    text=question_data.text,
                    priority=question_data.priority,
                    quiz=quiz,
                )
                question.save()
                for answer_data in question_data.answers:
                    answer = Answer(
                        text=answer_data.text,
                        is_correct=answer_data.is_correct,
                        question=question,
                    )
                    answer.save()
            content_type = CourseContentType.QUIZ

        elif isinstance(self.content, DecisionCreate):
            decision = DecisionPoint(
                title=self.content.title,
                prompt=self.content.prompt,
                deadline_days=self.content.deadline_days,
                reminder_interval_days=self.content.reminder_interval_days,
            )
            decision.save()
            for order, option in enumerate(self.content.options, start=1):
                DecisionOption.objects.create(decision=decision, text=option.text, order=order)
            content_type = CourseContentType.DECISION

        elif isinstance(self.content, GateCreate):
            gate = Gate(
                title=self.content.title,
                key=self.content.key,
                message=self.content.message,
                unlocked_subject=self.content.unlocked_subject,
                unlocked_message=self.content.unlocked_message,
                timeout_days=self.content.timeout_days,
                timeout_action=self.content.timeout_action.value,
            )
            gate.save()
            content_type = CourseContentType.GATE

        course_content = CourseContent.objects.create(
            course=course,
            track_id=self.track_id,
            priority=self.required_priority,
            waiting_period=self.waiting_period.to_seconds(),
            assignment=assignment,
            lesson=lesson,
            quiz=quiz,
            decision=decision,
            gate=gate,
            type=content_type,
        )

        return course_content


class UpdateCourseContentRequest(BaseModel):
    priority: Optional[int] = Field(gt=0, examples=[1], default=None)
    waiting_period: Optional[WaitingPeriod] = None
    lesson: Optional[LessonUpdate] = None
    quiz: Optional[UpdateQuiz] = None
    assignment: Optional[AssignmentUpdate] = None
    decision: Optional[DecisionUpdate] = None
    gate: Optional[GateUpdate] = None
    is_published: Optional[bool] = None
    # Present-but-null moves the content back to the main spine, so this is read through
    # model_fields_set rather than compared against None.
    track_id: Optional[int] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def check_at_least_one(self) -> "UpdateCourseContentRequest":
        fields = [
            self.priority,
            self.waiting_period,
            self.lesson,
            self.quiz,
            self.assignment,
            self.decision,
            self.gate,
            self.is_published,
        ]
        if not any(f is not None for f in fields) and "track_id" not in self.model_fields_set:
            raise ValueError(
                "At least one of 'priority', 'waiting_period', 'lesson', 'quiz',"
                " 'assignment', 'decision', 'gate', 'is_published', or 'track_id' must be provided."
            )
        return self


class CourseContentResponse(BaseModel):
    id: int
    priority: int
    waiting_period: int
    type: str
    lesson: Optional[LessonResponse] = None
    quiz: Optional[QuizResponse] = None
    assignment: Optional[AssignmentResponse] = None
    decision: Optional[DecisionPointResponse] = None
    gate: Optional[GateResponse] = None
    is_published: bool
    track_id: Optional[int] = None
    is_branch_point: bool = False

    @field_serializer("waiting_period")
    def serialize_waiting_period(self, waiting_period: int) -> dict:
        return WaitingPeriod.from_seconds(waiting_period).model_dump()

    model_config = ConfigDict(from_attributes=True)


class CourseContentSummaryResponse(BaseModel):
    id: int
    title: str
    priority: int
    waiting_period: int
    is_published: bool
    type: str
    track_id: Optional[int] = None
    limited_attempts: Optional[bool] = None
    is_blocking: Optional[bool] = None
    gate_key: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def gate_key_from_content(cls, data: Any) -> Any:
        if isinstance(data, CourseContent):
            return {
                **{name: getattr(data, name) for name in cls.model_fields if name != "gate_key"},
                "gate_key": data.gate.key if data.gate else None,
            }
        return data

    @field_serializer("waiting_period")
    def serialize_waiting_period(self, waiting_period: int) -> dict:
        return WaitingPeriod.from_seconds(waiting_period).model_dump()

    model_config = ConfigDict(from_attributes=True)


class ReorderCourseContentsRequest(BaseModel):
    ordered_content_ids: list[int] = Field(min_length=2, examples=[[3, 1, 2]])
