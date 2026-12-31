import pytest

from django_email_learning.models import Newsletter, NewsletterSubscriber
from django_email_learning.services.newsletter_subscription_service import (
    default_max_subscribers,
    subscribe_on_enrollment,
)


@pytest.fixture()
def newsletter(db) -> Newsletter:
    return Newsletter.objects.create(title="Weekly", organization_id=1)


def test_subscribes_unconfirmed_while_there_is_room(newsletter):
    subscribe_on_enrollment(newsletter, "new@example.com", max_subscribers=1)

    assert not newsletter.subscribers.get().is_confirmed


def test_skips_a_full_newsletter(newsletter):
    NewsletterSubscriber.objects.create(newsletter=newsletter, email="first@example.com")

    subscribe_on_enrollment(newsletter, "new@example.com", max_subscribers=1)

    assert [s.email for s in newsletter.subscribers.all()] == ["first@example.com"]


def test_keeps_an_existing_subscriber_of_a_full_newsletter(newsletter):
    existing = NewsletterSubscriber.objects.create(newsletter=newsletter, email="first@example.com")

    subscribe_on_enrollment(newsletter, "first@example.com", max_subscribers=1)

    assert newsletter.subscribers.get() == existing


def test_default_max_subscribers_reads_the_setting(settings):
    settings.DJANGO_EMAIL_LEARNING = {"NEWSLETTERS": {"MAX_SUBSCRIBER_PER_NEWSLETTER": 7}}
    assert default_max_subscribers() == 7

    settings.DJANGO_EMAIL_LEARNING = {}
    assert default_max_subscribers() == 500
