import json
from typing import Any, Optional

from django.http import HttpRequest, HttpResponse
from django.template.response import SimpleTemplateResponse
from django.utils.translation import get_language
from django.views import View

from django_email_learning.models import ContentDelivery, Course, Enrollment, Newsletter
from django_email_learning.services import jwt_service
from django_email_learning.services.learner_language import language_of


def _token_of(request: HttpRequest) -> Optional[str]:
    if request.method != "POST":
        return request.GET.get("token")
    if request.content_type in ("application/x-www-form-urlencoded", "multipart/form-data"):
        return request.POST.get("token")
    try:
        payload = json.loads(request.body)
    except ValueError:
        return None
    return payload.get("token") if isinstance(payload, dict) else None


def course_of_token(token: Optional[str]) -> Optional[Course]:
    """The course a learner's link belongs to, also when the link has expired or was used.

    Only for choosing a language: it does not say that the link may still be used.
    """
    if not token:
        return None
    try:
        claims = jwt_service.decode_jwt(token, verify_expiration=False)
    except jwt_service.InvalidTokenException:
        return None
    if "delivery_id" in claims:
        delivery = ContentDelivery.objects.select_related("enrollment__course").filter(id=claims["delivery_id"]).first()
        return delivery.enrollment.course if delivery else None
    if "enrollment_id" in claims:
        enrollment = Enrollment.objects.select_related("course").filter(id=claims["enrollment_id"]).first()
        return enrollment.course if enrollment else None
    if "course_slug" in claims:
        return Course.objects.filter(slug=claims["course_slug"], organization_id=claims["organization_id"]).first()
    return None


class LearnerLanguageMixin(View):
    """Answers a learner in the language of the course, or newsletter, their link belongs to."""

    def get_language_source(self, request: HttpRequest, **kwargs: Any) -> Course | Newsletter | None:
        return course_of_token(_token_of(request))

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:  # type: ignore[override]
        source = self.get_language_source(request, **kwargs)
        # The request is the learner's, so its language is the next best one.
        with language_of(source, prefer_active=True):
            response = super().dispatch(request, *args, **kwargs)
            if isinstance(response, SimpleTemplateResponse):
                # Otherwise rendered after the view returns, in the language of the request.
                response.render()
            if source:
                # LocaleMiddleware would state the language of the request.
                response.headers.setdefault("Content-Language", get_language() or "")
        return response  # type: ignore[return-value]
