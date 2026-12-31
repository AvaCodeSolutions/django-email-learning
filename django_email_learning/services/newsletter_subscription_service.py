import logging

from django.conf import settings

from django_email_learning.models import Newsletter, NewsletterSubscriber

logger = logging.getLogger(__name__)


def default_max_subscribers() -> int:
    return (
        getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("NEWSLETTERS", {}).get("MAX_SUBSCRIBER_PER_NEWSLETTER", 500)
    )


def has_room_for(newsletter: Newsletter, email: str, max_subscribers: int) -> bool:
    """Whether `email` can be on the newsletter's list. An existing subscriber always can."""
    subscribers = newsletter.subscribers.all()
    return subscribers.count() < max_subscribers or subscribers.filter(email=email).exists()


def subscribe_on_enrollment(newsletter: Newsletter, email: str, max_subscribers: int) -> None:
    """Subscribe a learner who opted in while enrolling, unless the newsletter is full.

    The subscriber is created unconfirmed and without a confirmation email: activating the
    enrollment confirms it. A full newsletter never blocks the enrollment itself.
    """
    if not has_room_for(newsletter, email, max_subscribers):
        logger.warning(f"Newsletter {newsletter.id} is full; enrolling without subscribing the learner")
        return
    NewsletterSubscriber.objects.get_or_create(newsletter=newsletter, email=email)
