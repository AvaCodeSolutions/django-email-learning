import io
import logging
import uuid
from datetime import datetime
from typing import Any

import qrcode
from django.conf import settings
from django.core.files.storage import default_storage
from django.http import HttpRequest, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.formats import date_format
from django.utils.translation import get_language, get_language_info, gettext as _
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic.base import TemplateResponseMixin

from django_email_learning.models import (
    Certificate,
    ContentDelivery,
    Course,
    Enrollment,
    EnrollmentStatus,
    Newsletter,
    Organization,
)
from django_email_learning.personalised.language import LearnerLanguageMixin
from django_email_learning.personalised.serializers import PublicDecisionSerializer, PublicQuizSerializer
from django_email_learning.services import jwt_service, quiz_link_service
from django_email_learning.services.command_models.unsubscribe_command import (
    UnsubscribeCommand,
)
from django_email_learning.services.command_models.verify_enrollment_command import (
    VerifyEnrollmentCommand,
)
from django_email_learning.services.enrollment_emails import enrollment_id_from_open_token

DJANGO_EMAIL_LEARNING_SETTINGS: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})


def _custom_logo_context() -> dict | None:
    logo_settings = DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO")
    if not logo_settings:
        return None
    return {
        "horizontalLight": logo_settings.get("HORIZONTAL_LOCKUP", {}).get("LIGHT_BACKGROUND"),
        "horizontalDark": logo_settings.get("HORIZONTAL_LOCKUP", {}).get("DARK_BACKGROUND"),
        "verticalLight": logo_settings.get("VERTICAL_LOCKUP", {}).get("LIGHT_BACKGROUND"),
        "verticalDark": logo_settings.get("VERTICAL_LOCKUP", {}).get("DARK_BACKGROUND"),
    }


def _logo_context(organization: Organization | None = None) -> dict | None:
    """Prefers the organization's own logo, falling back to the platform-wide LOGO setting."""
    if organization is not None and organization.logo:
        org_logo_url = organization.logo.url
        return {
            "horizontalLight": org_logo_url,
            "horizontalDark": org_logo_url,
            "verticalLight": org_logo_url,
            "verticalDark": org_logo_url,
        }
    return _custom_logo_context()


@method_decorator(ensure_csrf_cookie, name="dispatch")
class BaseTemplateView(LearnerLanguageMixin, TemplateResponseMixin):
    def error_response(
        self,
        message: str,
        exception: Exception | None,
        status_code: int = 500,
        title: str | None = None,
        organization: Organization | None = None,
    ) -> HttpResponse:
        error_ref = uuid.uuid4().hex
        if exception:
            logging.exception(f"{message} - Ref: {error_ref}", extra={"error_ref": error_ref})
        else:
            logging.error(f"{message} - Ref: {error_ref}", extra={"error_ref": error_ref})
        current_lang_code = get_language()
        lang_info = get_language_info(current_lang_code)
        return self.render_to_response(
            context={
                "appContext": {
                    "ref": error_ref,
                    "errorMessage": message,
                    "direction": "rtl" if lang_info["bidi"] else "ltr",
                    "customLogo": _logo_context(organization),
                    "localeMessages": {
                        "error": _("Error"),
                        "close_window_message": _("You can now close this window."),
                    },
                },
                "page_title": title or _("Error"),
            },
            status=status_code,
        )

    def decode_token(self, token: str) -> dict:
        return jwt_service.decode_jwt(token=token)

    def get_decoded_token(self, request, token_source: str = "GET") -> dict | HttpResponse:  # type: ignore[no-untyped-def]
        token_data = request.GET if token_source == "GET" else request.POST
        try:
            token = token_data["token"]
        except KeyError as e:
            return self.error_response(
                message=_("The link is not valid."),
                exception=e,
                status_code=400,
                title=_("Invalid Link"),
            )
        try:
            return self.decode_token(token)
        except jwt_service.InvalidTokenException as e:
            return self.error_response(
                message=_("The link is not valid."),
                exception=e,
                status_code=400,
                title=_("Invalid Link"),
            )
        except jwt_service.ExpiredTokenException as e:
            return self.error_response(
                message=_("The link has expired."),
                exception=e,
                status_code=410,
                title=_("Expired Link"),
            )

    def get_token_and_decoded_token(self, request) -> tuple[str, dict] | HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request)
        if isinstance(decoded_token, HttpResponse):
            return decoded_token
        return request.GET.get("token", ""), decoded_token

    def get_app_context(self, organization: Organization | None = None) -> dict:  # type: ignore[no-untyped-def]
        current_lang_code = get_language()
        lang_info = get_language_info(current_lang_code)
        return {
            "direction": "rtl" if lang_info["bidi"] else "ltr",
            "customLogo": _logo_context(organization),
        }

    def delivery_from_token(self, request) -> ContentDelivery | HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request)
        if isinstance(decoded_token, HttpResponse):
            return decoded_token  # Return error response if token is invalid
        try:
            delivery = ContentDelivery.objects.get(
                id=decoded_token["delivery_id"],
                hash_value=decoded_token["delivery_hash"],
            )
            return delivery
        except ContentDelivery.DoesNotExist as e:
            return self.error_response(
                message=_("The delivery does not exist."),
                exception=e,
                status_code=404,
                title=_("Invalid Delivery"),
            )


class AssignmentPublicView(BaseTemplateView):
    template_name = "personalised/assignment_public.html"

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        token_and_decoded = self.get_token_and_decoded_token(request)
        if isinstance(token_and_decoded, HttpResponse):
            return token_and_decoded

        token, decoded_token = token_and_decoded
        try:
            delivery = ContentDelivery.objects.get(
                id=decoded_token["delivery_id"],
                hash_value=decoded_token["delivery_hash"],
            )
            enrollment = delivery.enrollment
            if enrollment.status != EnrollmentStatus.ACTIVE:
                return self.error_response(
                    message=_("This assignment is no longer valid."),
                    exception=ValueError("Enrollment is not active"),
                    title=_("Invalid Assignment"),
                )
            assignment = delivery.course_content.assignment
            if not assignment:
                return self.error_response(
                    message=_("There is no assignment associated with this link."),
                    exception=None,
                    title=_("Invalid Assignment"),
                )
            if not delivery.course_content.is_published:
                return self.error_response(
                    message=_("There is no valid assignment associated with this link."),
                    exception=ValueError("Assignment is not published"),
                    title=_("Invalid Assignment"),
                )
            assignment_data = {
                "id": assignment.id,
                "title": assignment.title,
                "description": assignment.description,
                "requires_file_submission": assignment.requires_file_submission,
                "requires_text_submission": assignment.requires_text_submission,
            }
            return self.render_to_response(
                context={
                    "appContext": {
                        "assignment": assignment_data,
                        "contentLanguage": enrollment.course.language,
                        "token": token,
                        "csrfToken": request.META.get("CSRF_COOKIE", ""),
                        "apiEndpoint": reverse("django_email_learning:api_personalised:assignment_submission"),
                        "fileUploadApiEndpoint": reverse("django_email_learning:api_personalised:file_upload"),
                        "localeMessages": {
                            "text_submission_label": _("Your Answer"),
                            "file_submission_label": _("Upload Your File"),
                            "text_submission_required": _("Text submission is required."),
                            "file_submission_required": _("File submission is required."),
                            "upload_before_submit": _("Upload your file first, then submit the form."),
                            "remove_file": _("Remove File"),
                            "uploading": _("Uploading..."),
                            "file_upload_error": _("File upload failed."),
                            "submission_success": _("Your assignment has been submitted successfully!"),
                            "submission_error": _(
                                "An error occurred while submitting your assignment. Please try again later."
                            ),
                            "submit": _("Submit"),
                            "close_window_message": _("You can now close this window!"),
                        },
                    }
                    | self.get_app_context(),
                    "page_title": assignment.title,
                }
            )

        except ContentDelivery.DoesNotExist as e:
            if ContentDelivery.objects.filter(  # type: ignore[misc]
                id=decoded_token.get("delivery_id")
            ).exists():
                return self.render_to_response(
                    context={
                        "appContext": {
                            "errorMessage": _("The assignment link has already been used and is not valid anymore."),
                            "localeMessages": {
                                "error": _("Error"),
                                "close_window_message": _("You can now close this window!"),
                            },
                        }
                        | self.get_app_context(),
                        "page_title": _("Invalid Assignment"),
                    }
                )
            return self.error_response(
                message=_("An error occurred while retrieving the assignment"),
                exception=e,
                title=_("Error"),
                status_code=410,
            )


class DecisionPublicView(BaseTemplateView):
    template_name = "personalised/decision_public.html"

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        token_and_decoded = self.get_token_and_decoded_token(request)
        if isinstance(token_and_decoded, HttpResponse):
            return token_and_decoded

        token, decoded_token = token_and_decoded
        try:
            delivery = ContentDelivery.objects.get(
                id=decoded_token["delivery_id"],
                hash_value=decoded_token["delivery_hash"],
            )
        except ContentDelivery.DoesNotExist as e:
            # Answering retires the link, so a delivery that exists under another hash was answered.
            if ContentDelivery.objects.filter(id=decoded_token.get("delivery_id")).exists():  # type: ignore[misc]
                return self.render_to_response(
                    context={
                        "appContext": {
                            "errorMessage": _("This question has already been answered, so the link no longer works."),
                            "localeMessages": {"error": _("Error")},
                        }
                        | self.get_app_context(),
                        "page_title": _("Already Answered"),
                    },
                    status=410,
                )
            return self.error_response(
                message=_("An error occurred while retrieving the question"),
                exception=e,
                title=_("Error"),
                status_code=410,
            )

        if delivery.enrollment.status != EnrollmentStatus.ACTIVE:
            return self.error_response(
                message=_("This question is no longer valid."),
                exception=ValueError("Enrollment is not active"),
                title=_("Invalid Question"),
            )
        decision = delivery.course_content.decision
        if not decision:
            return self.error_response(
                message=_("There is no question associated with this link."),
                exception=None,
                title=_("Invalid Question"),
            )
        if not delivery.course_content.is_published:
            return self.error_response(
                message=_("There is no valid question associated with this link."),
                exception=ValueError("Decision is not published"),
                title=_("Invalid Question"),
            )
        return self.render_to_response(
            context={
                "appContext": {
                    "decision": PublicDecisionSerializer.model_validate(decision).model_dump(),
                    "contentLanguage": delivery.enrollment.course.language,
                    "token": token,
                    "csrfToken": request.META.get("CSRF_COOKIE", ""),
                    "apiEndpoint": reverse("django_email_learning:api_personalised:decision_submission"),
                    "localeMessages": {
                        "choose_an_answer": _("Choose one answer"),
                        "submit": _("Submit"),
                        "submission_error": _("Your answer could not be recorded. Please try again later."),
                        "close_window_message": _("You can now close this window!"),
                        "error": _("Error"),
                    },
                }
                | self.get_app_context(),
                "page_title": decision.title,
            }
        )


class QuizPublicView(BaseTemplateView):
    template_name = "personalised/quiz_public.html"

    def decode_token(self, token: str) -> dict:
        return quiz_link_service.decode_quiz_token(token)

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        token_and_decoded = self.get_token_and_decoded_token(request)
        if isinstance(token_and_decoded, HttpResponse):
            return token_and_decoded

        token, decoded_token = token_and_decoded
        try:
            question_ids = decoded_token.get("question_ids", [])
            delivery = ContentDelivery.objects.get(
                id=decoded_token["delivery_id"],
                hash_value=decoded_token["delivery_hash"],
            )
            enrollment = delivery.enrollment
            if not quiz_link_service.is_open(delivery):
                return self.error_response(
                    message=_("This quiz is no longer valid."),
                    exception=ValueError("Enrollment is not active"),
                    status_code=410,
                    title=_("Invalid Quiz"),
                )
            quiz = delivery.course_content.quiz
            if not quiz:
                return self.error_response(
                    message=_("There is no quiz associated with this link."),
                    exception=None,
                    title=_("Invalid Quiz"),
                )
            if not delivery.course_content.is_published:
                return self.error_response(
                    message=_("There is no valid quiz associated with this link."),
                    exception=ValueError("Quiz is not published"),
                    title=_("Invalid Quiz"),
                )
            quiz_data = PublicQuizSerializer.model_validate(quiz).model_dump()
            if question_ids:
                selected_questions = [q for q in quiz_data["questions"] if q["id"] in question_ids]
                # Only filter questions if all specified question IDs are valid and included in the quiz
                if len(selected_questions) == len(question_ids):
                    quiz_data["questions"] = selected_questions
            return self.render_to_response(
                context={
                    "appContext": {
                        "quiz": quiz_data,
                        "contentLanguage": enrollment.course.language,
                        "token": token,
                        "csrfToken": request.META.get("CSRF_COOKIE", ""),
                        "apiEndpoint": reverse("django_email_learning:api_personalised:quiz_submission"),
                        "localeMessages": {
                            "quiz_intro": _(
                                "Please select all correct answers for each question. Note that some questions may"
                                " have multiple correct answers. This quiz uses negative marking for incorrect"
                                " choices; if you are unsure, it is better to leave the question unanswered."
                            ),
                            "no_answer_warning": _(
                                "You have not selected any answers for this question. Are you sure you want to proceed?"
                            ),
                            "your_score": _("Your score"),
                            "error_loading_quiz": _("Error loading quiz"),
                            "ready_to_submit": _("Ready to submit?"),
                            "submit_quiz_note": _(
                                "Please keep in mind that this quiz uses negative marking for incorrect answers."
                                " If you are unsure of an answer, it may be better to leave it blank."
                            ),
                            "cancel": _("Cancel"),
                            "submit": _("Submit"),
                            "try_again": _("Try Again"),
                            "your_answer": _("Your Answer"),
                            "correct_answer": _("Correct answer"),
                            "submission_error": _("An error occurred while sending data. Please try again later."),
                            "close_window_message": _("You can now close this window!"),
                            "non_blocking_quiz_caption": _(
                                "This quiz is for practice and does not affect your course progress."
                                " The course content will be sent to you regardless of your quiz answers."
                            ),
                        },
                    }
                    | self.get_app_context(),
                    "page_title": quiz.title,
                }
            )

        except ContentDelivery.DoesNotExist as e:
            if ContentDelivery.objects.filter(  # type: ignore[misc]
                id=decoded_token.get("delivery_id")
            ).exists():
                return self.render_to_response(
                    context={
                        "appContext": {
                            "errorMessage": _("The quiz link has already been used and is not valid anymore."),
                            "localeMessages": {
                                "error": _("Error"),
                            },
                        }
                        | self.get_app_context(),
                        "page_title": _("Quiz Link Expired"),
                    },
                    status=410,
                )
            return self.error_response(
                message=_("An error occurred while retrieving the quiz"),
                exception=e,
                title=_("Error"),
                status_code=410,
            )


class CertificateFormView(BaseTemplateView):
    template_name = "personalised/certificate_form.html"

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request)
        if isinstance(decoded_token, HttpResponse):
            return decoded_token  # Return error response if token is invalid

        return self.render_to_response(
            context={
                "appContext": {
                    "csrfToken": request.META.get("CSRF_COOKIE", ""),
                    "token": request.GET.get("token", ""),
                    "apiEndpoint": reverse("django_email_learning:api_personalised:submit_certificate_form"),
                    "localeMessages": {
                        "form_title": _("Certificate of Completion"),
                        "form_intro": _(
                            "Congratulations on completing the course! To issue your certificate,"
                            " please enter the name you would like displayed on it."
                        ),
                        "full_name": _("Full Name"),
                        "full_name_required": _("Full Name is required"),
                        "error_sending_data": _("An error occurred while sending data. Please try again later."),
                        "form_submission_success": _("Your certificate name has been submitted successfully!"),
                        "submit": _("Submit"),
                        "view_certificate": _("View Certificate"),
                    },
                }
                | self.get_app_context(),
                "page_title": _("Certificate of Completion"),
            }
        )


class VerifyEnrollmentView(BaseTemplateView):
    template_name = "personalised/command_result.html"

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request)
        if isinstance(decoded_token, HttpResponse):
            return decoded_token  # Return error response if token is invalid
        enrollment_id = decoded_token["enrollment_id"]
        verification_code = decoded_token["verification_code"]

        enrollment = Enrollment.objects.select_related("course__organization").filter(id=enrollment_id).first()
        organization = enrollment.course.organization if enrollment else None

        command = VerifyEnrollmentCommand(
            command_name="verify_enrollment",
            enrollment_id=enrollment_id,
            verification_code=verification_code,
        )
        try:
            command.execute()
        except Exception as e:
            return self.error_response(
                message=_("An error occurred during enrollment verification."),
                exception=e,
                title=_("Verification Error"),
                organization=organization,
            )

        # A course whose public page doesn't exist has no link to share, so the
        # page falls back to the close-window hint.
        course = enrollment.course if enrollment else None
        share_url = course.public_url if course else None
        share_title = course.title if course and share_url else None
        return self.render_to_response(
            context={
                "page_title": _("Enrollment Verified"),
                "appContext": {
                    "successMessage": _("Your enrollment has been successfully verified."),
                    "shareUrl": share_url,
                    "shareTitle": share_title,
                    "localeMessages": {
                        "Confirm": _("Confirm"),
                        "close_window_message": _("You can now close this window."),
                        "share_after_enrollment": _("Know someone who would enjoy this course? Share it with them."),
                        # Translators: PLATFORM is a social network name, such as LinkedIn.
                        "share_on": _("Share on PLATFORM"),
                        "share_by_email": _("Share by email"),
                        "copy_link": _("Copy link"),
                        "link_copied": _("Link copied"),
                        "more_share_options": _("More sharing options"),
                    },
                }
                | self.get_app_context(organization),
            }
        )


# Keeps the unsubscribe token out of the confirm POST's Referer header (and
# therefore out of access logs / APM traces of that request). SecurityMiddleware
# only sets Referrer-Policy if it isn't already present, so this wins.
_UNSUBSCRIBE_REFERRER_POLICY = "strict-origin"


def _looks_automated(request) -> bool:  # type: ignore[no-untyped-def]
    """
    Whether the unsubscribe POST carries Fetch Metadata that a real same-origin
    form submission never would: a cross-site origin, or a `fetch()`/XHR call
    rather than a top-level navigation. This catches email link scanners and
    mail sandboxes that POST the confirmation form programmatically.

    It deliberately does not require `Sec-Fetch-User: ?1` — Safari omits that
    header entirely, and some CDNs strip it — so the explicit confirmation
    checkbox is the primary human gate and this is a secondary filter. Clients
    that send no Fetch Metadata headers at all are not judged here.
    """
    fetch_site = request.headers.get("Sec-Fetch-Site")
    fetch_mode = request.headers.get("Sec-Fetch-Mode")
    fetch_dest = request.headers.get("Sec-Fetch-Dest")

    if fetch_site is not None and fetch_site not in ("same-origin", "same-site", "none"):
        return True
    if fetch_mode is not None and fetch_mode != "navigate":
        return True
    if fetch_dest is not None and fetch_dest != "document":
        return True
    return False


class UnsubscribeView(BaseTemplateView):
    template_name = "personalised/command_result.html"

    def _render_confirmation(  # type: ignore[no-untyped-def]
        self,
        request,
        organization: Organization | None,
        *,
        confirm_required: bool = False,
    ) -> HttpResponse:
        locale_messages = {
            "Unsubscribe": _("Unsubscribe"),
            "confirm_checkbox_label": _("Yes, unsubscribe me from this course"),
        }
        if confirm_required:
            locale_messages["confirm_required_message"] = _("Please tick the box to confirm, then choose Unsubscribe.")
        response = self.render_to_response(
            context={
                "page_title": _("Confirm Unsubscription"),
                "appContext": {
                    "confirmationMessage": _("Are you sure you want to unsubscribe from our mailing list?"),
                    "confirmUrl": request.path,
                    "confirmToken": request.POST.get("token") or request.GET.get("token"),
                    "localeMessages": locale_messages,
                }
                | self.get_app_context(organization),
            }
        )
        response["Referrer-Policy"] = _UNSUBSCRIBE_REFERRER_POLICY
        return response

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request)
        if isinstance(decoded_token, HttpResponse):
            return decoded_token  # Return error response if token is invalid
        organization = Organization.objects.filter(id=decoded_token["organization_id"]).first()
        return self._render_confirmation(request, organization)

    def post(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        decoded_token = self.get_decoded_token(request, token_source="POST")
        if isinstance(decoded_token, HttpResponse):
            return decoded_token  # Return error response if token is invalid
        organization = Organization.objects.filter(id=decoded_token["organization_id"]).first()

        if request.POST.get("confirm") != "on":
            return self._render_confirmation(request, organization, confirm_required=True)

        if _looks_automated(request):
            logging.warning(
                "Unsubscribe confirmation rejected as automated "
                "(sec-fetch-site=%r, sec-fetch-mode=%r, sec-fetch-dest=%r)",
                request.headers.get("Sec-Fetch-Site"),
                request.headers.get("Sec-Fetch-Mode"),
                request.headers.get("Sec-Fetch-Dest"),
            )
            return self._render_confirmation(request, organization)

        command = UnsubscribeCommand(
            email=decoded_token["email"],
            course_slug=decoded_token["course_slug"],
            organization_id=decoded_token["organization_id"],
        )
        try:
            command.execute()
        except Exception as e:
            return self.error_response(
                message=_("An error occurred during unsubscription."),
                exception=e,
                title=_("Unsubscription Error"),
                organization=organization,
            )
        response = self.render_to_response(
            context={
                "page_title": _("Unsubscribed"),
                "appContext": {
                    "successMessage": _("You have been successfully unsubscribed from our mailing list."),
                    "localeMessages": {
                        "close_window_message": _("You can now close this window."),
                    },
                }
                | self.get_app_context(organization),
            }
        )
        response["Referrer-Policy"] = _UNSUBSCRIBE_REFERRER_POLICY
        return response


def _issue_date(issued_at: datetime) -> str:
    if (get_language() or "en").startswith("en"):
        return date_format(issued_at, "F d, Y")
    return date_format(issued_at, "DATE_FORMAT")


class CertificateView(BaseTemplateView):
    template_name = "personalised/certificate.html"

    def get_language_source(self, request: HttpRequest, **kwargs: Any) -> Course | Newsletter | None:
        id_parts = kwargs.get("certificate_number", "").split("-")
        if len(id_parts) != 4 or not id_parts[2].isdecimal():
            return None
        certificate = (
            Certificate.objects.select_related("enrollment__course")
            .filter(id=id_parts[2], random_suffix=id_parts[3])
            .first()
        )
        return certificate.enrollment.course if certificate else None

    def get(self, request, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        certificate_number = kwargs.get("certificate_number")
        if not certificate_number:
            return self.error_response(
                message=_("Certificate number is required."),
                exception=ValueError("Certificate number is required"),
                status_code=400,
                title=_("Invalid Certificate"),
            )
        id_parts = certificate_number.split("-")
        if len(id_parts) != 4:
            return self.error_response(
                message=_("Invalid certificate number format."),
                exception=ValueError("Invalid certificate number format"),
                status_code=400,
                title=_("Invalid Certificate"),
            )
        certificate_id = id_parts[2]
        random_suffix = id_parts[3]
        try:
            certificate = Certificate.objects.get(id=certificate_id, random_suffix=random_suffix)
        except Certificate.DoesNotExist:
            return self.error_response(
                message=_("Certificate not found."),
                exception=ValueError("Certificate not found"),
                status_code=404,
                title=_("Certificate Not Found"),
            )

        path = reverse(
            "django_email_learning:personalised:certificate",
            kwargs={"certificate_number": certificate_number},
        )
        full_url = request.build_absolute_uri(path)

        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(full_url)
        qr.make(fit=True)

        qrcode_img = qr.make_image(fill_color="black", back_color="transparent").convert("RGBA")  # type: ignore[union-attr]

        img_byte_arr = io.BytesIO()
        qrcode_img.save(img_byte_arr, format="PNG")

        media_path = f"certificates/{certificate.enrollment.course.organization.id}/{certificate_number}.png"
        default_storage.save(media_path, img_byte_arr)
        absolute_media_url = default_storage.url(media_path)

        return self.render_to_response(
            context={
                "page_title": (
                    f"{_('Certificate of Completion')} | {certificate.enrollment.course.title}"
                    f" | {certificate.name_on_certificate}"
                ),
                "appContext": {
                    "name": certificate.name_on_certificate,
                    "courseTitle": certificate.enrollment.course.title,
                    "issueDate": _issue_date(certificate.issued_at),
                    "certificateNumber": certificate_number,
                    "customFields": certificate.custom_fields or [],
                    "organizationName": certificate.enrollment.course.organization.name,
                    "logoUrl": certificate.enrollment.course.organization.logo.url
                    if certificate.enrollment.course.organization.logo
                    else "",
                    "qrcodeUrl": absolute_media_url,
                    "localeMessages": {
                        "title": _("Certificate of Completion"),
                        "description": _(
                            "This certifies that {name} has successfully completed the {course_title} course"
                        ).format(
                            name=certificate.name_on_certificate,
                            course_title=certificate.enrollment.course.title,
                        ),
                        "issue_date": _("Issued on"),
                        "certificate_number": _("Certificate Number"),
                    },
                }
                | self.get_app_context(),
            }
        )


# 1×1 transparent GIF (43 bytes)
_TRANSPARENT_GIF = (
    b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00"
    b"\xff\xff\xff\x00\x00\x00\x21\xf9\x04\x01\x00\x00\x00"
    b"\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02"
    b"\x44\x01\x00\x3b"
)


class TrackOpenView(View):
    """
    Records the first open of a content delivery email.
    Used both as a tracking pixel (HTML emails) and via <amp-pixel> (AMP emails).
    Always returns a 1×1 transparent GIF so email clients don't show a broken image.
    """

    def get(self, request, hash_value: str, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        try:
            delivery = ContentDelivery.objects.get(hash_value=hash_value)
            if delivery.opened_at is None:
                delivery.opened_at = timezone.now()
                delivery.save(update_fields=["opened_at"])
        except ContentDelivery.DoesNotExist:
            pass  # Invalid hash — still return the pixel, don't error

        return HttpResponse(_TRANSPARENT_GIF, content_type="image/gif")


class TrackEnrollmentEmailOpenView(View):
    """Records the first open of the email a learner is sent as they enroll - the
    verification email, or a gated course's enrollment email - or, with `reminder`, of its
    reminder. Like `TrackOpenView`, it always returns the pixel.
    """

    reminder = False

    def get(self, request, token: str, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        enrollment_id = enrollment_id_from_open_token(token, reminder=self.reminder)
        if enrollment_id is not None:
            field = "enrollment_reminder_opened_at" if self.reminder else "enrollment_email_opened_at"
            Enrollment.objects.filter(id=enrollment_id, **{f"{field}__isnull": True}).update(**{field: timezone.now()})
        return HttpResponse(_TRANSPARENT_GIF, content_type="image/gif")
