"""Decides whether a learner may still use the link to a quiz.

A blocking quiz has a real deadline. A practice quiz is optional: its deadline only
decides when the course moves on without an answer, so the quiz itself stays open, also
after the course is completed.
"""

from django_email_learning.models import ContentDelivery, EnrollmentStatus
from django_email_learning.services import jwt_service


def decode_quiz_token(token: str) -> dict:
    """Like `jwt_service.decode_jwt`, but the link to a practice quiz never expires.

    Decided here rather than by the expiry inside the token, so that it also holds for
    links that were emailed earlier.
    """
    try:
        return jwt_service.decode_jwt(token=token)
    except jwt_service.ExpiredTokenException:
        decoded = jwt_service.decode_jwt(token=token, verify_expiration=False)
        if ContentDelivery.objects.filter(
            id=decoded.get("delivery_id", 0), course_content__quiz__is_blocking=False
        ).exists():
            return decoded
        raise


def is_open(delivery: ContentDelivery) -> bool:
    """Whether the enrollment behind `delivery` still allows its quiz to be taken."""
    if delivery.enrollment.status == EnrollmentStatus.COMPLETED:
        return not delivery.course_content.is_blocking
    return delivery.enrollment.status == EnrollmentStatus.ACTIVE
