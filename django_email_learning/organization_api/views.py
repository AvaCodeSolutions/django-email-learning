"""The organization-scoped public API (v1).

Authenticated with an organization API key rather than a session. Every view
reads the organization from `request.organization`, which the decorator takes
from the key itself — never from the request body or the URL, so a key can only
ever act on the organization it was issued for.

Distinct from `public.api`, which is the unauthenticated, embeddable surface
for third-party pages: that one is gated by a publishable embed token and is
deliberately limited to what an anonymous visitor may do.
"""

import json
import logging
import uuid

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from pydantic import ValidationError

from django_email_learning.decorators import require_organization_api_key
from django_email_learning.models import (
    ApiKeyScope,
    Course,
    CourseContent,
    CourseContentType,
    Enrollment,
    EnrollmentStatus,
    GateUnlockSource,
    waiting_gate_delivery,
)
from django_email_learning.organization_api import serializers
from django_email_learning.organization_api.openapi import (
    OperationSpec,
    ResponseSpec,
    build_openapi_schema,
)
from django_email_learning.organization_api.serializers import (
    AlreadyEnrolledResponse,
    EnrollmentCreatedResponse,
    ErrorResponse,
    ErrorWithReferenceResponse,
    GateUnlockResponse,
    PingResponse,
)
from django_email_learning.public.api.rate_limiting import is_rate_limited
from django_email_learning.services.command_models.enroll_command import EnrollCommand
from django_email_learning.services.command_models.exceptions.blocked_email_error import (
    BlockedEmailError,
)
from django_email_learning.services.command_models.exceptions.enrollment_already_exists_error import (
    EnrollmentAlreadyExistsError,
)
from django_email_learning.services.command_models.exceptions.invalid_course_slug_error import (
    InvalidCourseSlugError,
)
from django_email_learning.services.command_models.exceptions.learner_cap_exceeded_error import (
    LearnerCapExceededError,
)
from django_email_learning.services.command_models.verify_enrollment_command import (
    VerifyEnrollmentCommand,
)
from django_email_learning.services.enrollment_confirmation_service import ConfirmOutcome, confirm_gated_enrollment
from django_email_learning.services.gate_service import UnlockOutcome, unlock_gate
from django_email_learning.services.newsletter_subscription_service import (
    default_max_subscribers,
    subscribe_on_enrollment,
)
from django_email_learning.services.utils import mask_email

logger = logging.getLogger(__name__)

DEFAULT_RATE_LIMITS = {
    "PER_KEY_LIMIT": 120,
    "PER_KEY_WINDOW_SECONDS": 60,
}

TOO_MANY_REQUESTS_MESSAGE = "Too many requests. Please try again later."
INVALID_JSON_MESSAGE = "Invalid JSON payload"


def get_rate_limit_settings() -> dict:
    configured = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("ORGANIZATION_API_RATE_LIMITS", {})
    return {**DEFAULT_RATE_LIMITS, **configured}


class RateLimitedApiView(View):
    """Applies a per-key request budget.

    Keyed on `key_id` rather than on the client IP: a server-to-server caller
    may sit behind a shared egress address, and the key is the thing whose
    usage we actually want to bound.
    """

    def check_rate_limit(self, request) -> JsonResponse | None:  # type: ignore[no-untyped-def]
        limits = get_rate_limit_settings()
        if is_rate_limited(
            f"org_api:{request.api_key.key_id}",
            limit=limits["PER_KEY_LIMIT"],
            window_seconds=limits["PER_KEY_WINDOW_SECONDS"],
        ):
            return JsonResponse({"error": TOO_MANY_REQUESTS_MESSAGE}, status=429)
        return None


@method_decorator(require_organization_api_key(), name="get")
class PingView(RateLimitedApiView):
    """Confirms a key authenticates, without acting on anything.

    Deliberately requires no scope: an integrator checking that its credential
    reaches us shouldn't need to hold a permission for an unrelated resource,
    so any organization key passes whatever it carries. It is still
    authenticated — an unauthenticated liveness probe would say nothing about
    the credential, which is the thing a caller is trying to verify.
    """

    openapi_operations = {
        "get": OperationSpec(
            operation_id="ping",
            summary="Check that an API key authenticates",
            description=(
                "Returns 200 for any valid, non-revoked, unexpired organization API key, whichever "
                "scopes it carries. Reads and changes nothing, so it is safe to call as a "
                "credential or connectivity check. It is rate limited like every other endpoint."
            ),
            responses={
                200: ResponseSpec("The API key is valid.", PingResponse),
                401: ResponseSpec("The API key is missing, malformed, unknown, revoked or expired.", ErrorResponse),
                403: ResponseSpec("The key is not an organization key.", ErrorResponse),
                429: ResponseSpec("The key's request budget for the current window is exhausted.", ErrorResponse),
            },
        )
    }

    def get(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        rate_limited = self.check_rate_limit(request)
        if rate_limited:
            return rate_limited

        return JsonResponse(PingResponse().model_dump(mode="json"), status=200)


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(require_organization_api_key(scopes=[ApiKeyScope.ENROLLMENTS_CREATE]), name="post")
class EnrollmentsView(RateLimitedApiView):
    openapi_operations = {
        "post": OperationSpec(
            operation_id="createEnrollment",
            summary="Enrol an email address in a course",
            description=(
                "Creates an enrollment. By default it is created already verified: it starts "
                "active, no verification email is sent, and the first content is scheduled "
                "immediately — the caller is trusted to have established that the address is the "
                "learner's. Send `verified: false` to instead email the learner a verification "
                "link and start the enrollment as unverified, becoming active once they confirm. "
                "The course is resolved against the organization the API key was issued for, so a "
                "slug belonging to another organization is reported as not found. The course must "
                "be enabled, but — unlike the embeddable public endpoint — it does not need to be "
                "public. A verified enrollment additionally requires the course to have at least "
                "one published content, since there would otherwise be nothing to schedule."
            ),
            request=serializers.EnrollmentCreateRequest,
            responses={
                201: ResponseSpec(
                    "Enrollment created — active, or pending the learner's verification if `verified` was false.",
                    EnrollmentCreatedResponse,
                ),
                200: ResponseSpec(
                    "A non-deactivated enrollment already exists for this learner and course; "
                    "nothing was created and no email was sent.",
                    AlreadyEnrolledResponse,
                ),
                400: ResponseSpec("The request body is malformed or fails validation.", ErrorResponse),
                401: ResponseSpec("The API key is missing, malformed, unknown, revoked or expired.", ErrorResponse),
                403: ResponseSpec(
                    "The key lacks the required scope or is not an organization key; "
                    "or the organization is inactive or at its learner cap, or the email is blocked.",
                    ErrorWithReferenceResponse,
                ),
                404: ResponseSpec("No enabled course with that slug in this organization.", ErrorResponse),
                429: ResponseSpec("The key's request budget for the current window is exhausted.", ErrorResponse),
                500: ResponseSpec(
                    "The enrollment could not be completed and nothing was created; safe to retry.",
                    ErrorWithReferenceResponse,
                ),
            },
        )
    }

    def get_max_subscribers(self) -> int:
        return default_max_subscribers()

    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        rate_limited = self.check_rate_limit(request)
        if rate_limited:
            return rate_limited

        if not request.organization.is_active:
            return JsonResponse({"error": "This organization is inactive and takes no new enrollments"}, status=403)

        try:
            payload = serializers.EnrollmentCreateRequest.model_validate(json.loads(request.body or "{}"))
        except json.JSONDecodeError:
            return JsonResponse({"error": INVALID_JSON_MESSAGE}, status=400)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)

        organization_id = request.organization.id

        # Unlike the embeddable endpoint this doesn't require the course to be
        # public - the caller holds a key for this organization, so a private
        # course of its own is legitimately within reach. It must still be
        # enabled, which EnrollCommand enforces.
        try:
            course = Course.objects.get(slug=payload.course_slug, organization_id=organization_id)
        except Course.DoesNotExist:
            return JsonResponse({"error": "Course not found"}, status=404)

        command = EnrollCommand(
            email=payload.email,
            course_slug=payload.course_slug,
            organization_id=organization_id,
            # A verification email only makes sense when the learner is the one
            # who has to confirm; a verified enrollment is activated below instead.
            no_verification=payload.verified,
        )
        try:
            # A verified enrollment takes two writes - create, then activate - and
            # a caller that sees an error should be able to retry rather than be
            # left with a half-activated row that reads back as already_enrolled.
            with transaction.atomic():
                command.execute()

                enrollment = (
                    Enrollment.objects.filter(
                        learner__email=payload.email,
                        learner__organization_id=organization_id,
                        course=course,
                    )
                    .select_related("learner", "course")
                    .order_by("-enrolled_at")
                    .first()
                )

                if payload.subscribe_to_newsletter and course.newsletter:
                    # Confirming is VerifyEnrollmentCommand's job, whether the
                    # learner triggers it or the activation below does — which is
                    # why the subscriber has to exist before that runs.
                    subscribe_on_enrollment(course.newsletter, payload.email, self.get_max_subscribers())

                if payload.verified and enrollment:
                    VerifyEnrollmentCommand(
                        enrollment_id=enrollment.id,
                        verification_code=enrollment.activation_code,  # type: ignore[arg-type]
                        skip_enrollment_gate=True,
                    ).execute()
                    enrollment.refresh_from_db()
        except EnrollmentAlreadyExistsError:
            return JsonResponse(serializers.AlreadyEnrolledResponse().model_dump(mode="json"), status=200)
        except InvalidCourseSlugError:
            return JsonResponse({"error": "Course not found"}, status=404)
        except BlockedEmailError as e:
            error_reference = uuid.uuid4()
            logger.warning(f"Blocked email error: {e} (error_id: {error_reference})")
            return JsonResponse({"error": "Email is blocked", "error_id": str(error_reference)}, status=403)
        except LearnerCapExceededError as e:
            error_reference = uuid.uuid4()
            logger.warning(f"Learner cap exceeded: {e} (error_id: {error_reference})")
            return JsonResponse({"error": "Not enough slots available", "error_id": str(error_reference)}, status=403)
        except Exception as e:
            error_reference = uuid.uuid4()
            logger.error(f"Unexpected error: {e} (error_id: {error_reference})")
            return JsonResponse({"error": "An unexpected error occurred", "error_id": str(error_reference)}, status=500)

        logger.info(
            "API key %s enrolled %s in course '%s' (organization %s)",
            request.api_key.key_id,
            mask_email(payload.email),
            payload.course_slug,
            organization_id,
        )
        # `enrollment` is None only if execute() succeeded but the row couldn't
        # be read back, which shouldn't happen. Omitting the key beats returning
        # one that claims an id we don't have.
        response = serializers.EnrollmentCreatedResponse(
            enrollment=serializers.EnrollmentResponse.from_django_model(enrollment) if enrollment else None
        )
        return JsonResponse(response.model_dump(mode="json", exclude_none=True), status=201)


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(require_organization_api_key(scopes=[ApiKeyScope.ENROLLMENTS_UPDATE]), name="post")
class GateUnlockView(RateLimitedApiView):
    openapi_operations = {
        "post": OperationSpec(
            operation_id="unlockGate",
            summary="Unlock a gate for an enrollment",
            description=(
                "A gate is a step in a course that holds a learner until something outside the "
                "course happens - a payment, an account being created, a form being submitted. "
                "This call is that signal. If the learner is waiting at the gate they move on to "
                "the rest of the course straight away; if they have not reached it yet, the unlock "
                "is kept and they pass through without stopping when they do. Calling it again "
                "for a gate that is already unlocked changes nothing, so it is safe to retry. "
                "The enrollment may be unverified or active, but not completed or deactivated. "
                "A course can also gate its enrollments: naming its enrollment gate key here "
                "confirms an unverified enrollment, which becomes active, gets its first content "
                "scheduled and is sent the course's welcome email."
            ),
            request=serializers.GateUnlockRequest,
            responses={
                200: ResponseSpec("The gate is unlocked for this enrollment.", GateUnlockResponse),
                400: ResponseSpec("The request body is malformed or fails validation.", ErrorResponse),
                401: ResponseSpec("The API key is missing, malformed, unknown, revoked or expired.", ErrorResponse),
                403: ResponseSpec("The key lacks the required scope or is not an organization key.", ErrorResponse),
                404: ResponseSpec(
                    "No enrollment with that id in this organization, or no gate with that key in its course.",
                    ErrorResponse,
                ),
                409: ResponseSpec(
                    "The enrollment has ended, or no gate was named and the learner is not waiting at one.",
                    ErrorResponse,
                ),
                429: ResponseSpec("The key's request budget for the current window is exhausted.", ErrorResponse),
            },
        )
    }

    def post(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        rate_limited = self.check_rate_limit(request)
        if rate_limited:
            return rate_limited

        try:
            payload = serializers.GateUnlockRequest.model_validate(json.loads(request.body or "{}"))
        except json.JSONDecodeError:
            return JsonResponse({"error": INVALID_JSON_MESSAGE}, status=400)
        except ValidationError as e:
            return JsonResponse({"error": e.json()}, status=400)

        try:
            enrollment = Enrollment.objects.select_related("learner", "course").get(
                id=kwargs["enrollment_id"], course__organization_id=request.organization.id
            )
        except Enrollment.DoesNotExist:
            return JsonResponse({"error": "Enrollment not found"}, status=404)

        course = enrollment.course
        enrollment_gate = course.enrollment_gate_key if course.is_enrollment_gated else None
        if enrollment_gate and (
            payload.gate == enrollment_gate
            or (payload.gate is None and enrollment.status == EnrollmentStatus.UNVERIFIED)
        ):
            return self._confirm_enrollment(request, enrollment, enrollment_gate)

        if payload.gate is not None:
            course_content = (
                CourseContent.objects.filter(
                    course_id=enrollment.course_id, type=CourseContentType.GATE, gate__key=payload.gate
                )
                .select_related("gate")
                .first()
            )
            if course_content is None:
                return JsonResponse({"error": "Gate not found"}, status=404)
        else:
            waiting = waiting_gate_delivery(enrollment) if enrollment.status == EnrollmentStatus.ACTIVE else None
            if waiting is None:
                return JsonResponse({"error": "The learner is not waiting at a gate"}, status=409)
            course_content = waiting.course_content

        result = unlock_gate(enrollment, course_content, GateUnlockSource.API, api_key=request.api_key)
        if result.outcome == UnlockOutcome.NOT_UNLOCKABLE:
            return JsonResponse({"error": "The enrollment has ended"}, status=409)

        logger.info(
            "API key %s unlocked gate '%s' for enrollment %s (%s)",
            request.api_key.key_id,
            course_content.gate.key,  # type: ignore[union-attr]
            enrollment.id,
            result.outcome,
        )
        enrollment.refresh_from_db()
        response = GateUnlockResponse(
            status=result.outcome.value,  # type: ignore[arg-type]
            gate=course_content.gate.key,  # type: ignore[union-attr]
            enrollment=serializers.EnrollmentResponse.from_django_model(enrollment),
        )
        return JsonResponse(response.model_dump(mode="json"), status=200)

    @staticmethod
    def _confirm_enrollment(request, enrollment: Enrollment, gate_key: str) -> JsonResponse:  # type: ignore[no-untyped-def]
        result = confirm_gated_enrollment(enrollment, GateUnlockSource.API, api_key=request.api_key)
        if result.outcome == ConfirmOutcome.NOT_CONFIRMABLE:
            return JsonResponse({"error": "The enrollment has ended"}, status=409)

        logger.info(
            "API key %s unlocked enrollment gate '%s' for enrollment %s (%s)",
            request.api_key.key_id,
            gate_key,
            enrollment.id,
            result.outcome,
        )
        enrollment.refresh_from_db()
        response = GateUnlockResponse(
            status="unlocked" if result.outcome == ConfirmOutcome.CONFIRMED else "already_unlocked",
            gate=gate_key,
            enrollment=serializers.EnrollmentResponse.from_django_model(enrollment),
        )
        return JsonResponse(response.model_dump(mode="json"), status=200)


def organization_api_docs_enabled() -> bool:
    return bool(getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("ORGANIZATION_API_DOCS_ENABLED", True))


class OpenApiSchemaView(View):
    """Serves the v1 OpenAPI document.

    Unauthenticated: it describes the shape of the API and carries no
    organization data, so it's the same information as the published reference.
    Deployments that would rather not advertise the surface can set
    ``DJANGO_EMAIL_LEARNING["ORGANIZATION_API_DOCS_ENABLED"] = False``.
    """

    # The document describes the API; listing itself in it adds nothing. This
    # is the only way to be routed without a spec — see test_openapi.py.
    openapi_exclude = True

    def get(self, request, *args, **kwargs) -> JsonResponse:  # type: ignore[no-untyped-def]
        if not organization_api_docs_enabled():
            return JsonResponse({"error": "Not found"}, status=404)
        return JsonResponse(build_openapi_schema(), json_dumps_params={"indent": 2})
