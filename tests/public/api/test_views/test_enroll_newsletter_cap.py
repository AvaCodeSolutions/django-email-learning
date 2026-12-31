import json

import pytest
from django.core.cache import cache
from django.urls import reverse

from django_email_learning.models import Enrollment, Newsletter, NewsletterSubscriber, Organization

EMAIL = "learner@example.com"


@pytest.fixture()
def full_newsletter(course, course_lesson_content, settings) -> Newsletter:
    """The linked newsletter of an enabled public course, with no room left."""
    cache.clear()
    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "EMBEDDABLE_ENROLLMENT_ENABLED": True,
        "NEWSLETTERS": {"MAX_SUBSCRIBER_PER_NEWSLETTER": 1},
    }
    newsletter = Newsletter.objects.create(title="Weekly", organization_id=course.organization_id)
    NewsletterSubscriber.objects.create(newsletter=newsletter, email="first@example.com")
    course.newsletter = newsletter
    course.enabled = True
    course.is_public = True
    course.save()
    return newsletter


def enroll_url(embedded: bool) -> str:
    if not embedded:
        return reverse("django_email_learning:api_public:enroll")
    organization = Organization.objects.get(id=1)
    organization.embed_token = Organization.generate_embed_token()
    organization.save(update_fields=["embed_token"])
    return reverse("django_email_learning:api_public:embed_enroll", kwargs={"token": organization.embed_token})


def enroll(client, course, embedded: bool):
    payload = {"email": EMAIL, "course_slug": course.slug, "subscribe_to_newsletter": True}
    if not embedded:
        payload["organization_id"] = course.organization_id
    return client.post(enroll_url(embedded), data=json.dumps(payload), content_type="application/json")


@pytest.mark.parametrize("embedded", [False, True])
def test_enrolling_skips_a_full_newsletter(anonymous_client, course, full_newsletter, embedded):
    response = enroll(anonymous_client, course, embedded)

    assert response.status_code == 200
    assert response.json()["status"] == "enrolled"
    assert Enrollment.objects.filter(learner__email=EMAIL, course=course).exists()
    assert not full_newsletter.subscribers.filter(email=EMAIL).exists()


@pytest.mark.parametrize("embedded", [False, True])
def test_enrolling_subscribes_while_there_is_room(anonymous_client, course, full_newsletter, embedded):
    full_newsletter.subscribers.all().delete()

    enroll(anonymous_client, course, embedded)

    assert full_newsletter.subscribers.filter(email=EMAIL).exists()


@pytest.mark.parametrize("is_full", [True, False])
def test_organization_page_offers_the_course_newsletter_only_with_room(
    anonymous_client, course, full_newsletter, is_full
):
    organization = course.organization
    organization.is_public = True
    organization.save()
    if not is_full:
        full_newsletter.subscribers.all().delete()

    response = anonymous_client.get(organization.get_public_path())

    [course_data] = response.context["appContext"]["organization"]["courses"]
    expected = (None, None) if is_full else (full_newsletter.id, full_newsletter.title)
    assert (course_data["newsletter_id"], course_data["newsletter_title"]) == expected
