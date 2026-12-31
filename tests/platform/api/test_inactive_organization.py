"""An inactive organization is read-only for its members, on every endpoint."""

import json

import pytest
from django.urls import URLPattern, get_resolver, reverse

from django_email_learning.decorators import INACTIVE_ORGANIZATION_ERROR
from django_email_learning.models import Course, Newsletter, NewsletterSubscriber, Organization, OrganizationUser
from django_email_learning.oauth_integrations.models import Session
from django_email_learning.services.jwt_service import generate_jwt

NAMESPACES = ("api_platform", "api_ai")
# Changes only which organization the user is working in.
ALLOWED = {"update_session"}
# Reserved for platform admins, whatever the status of the organization.
PLATFORM_ADMIN_ONLY = {
    ("organizations_list", "post"),
    ("organizations_detail", "delete"),
    ("api_keys_list", "post"),
    ("api_keys_detail", "delete"),
}


def _write_endpoints():
    found = []

    def walk(resolver, namespaces):
        for pattern in resolver.url_patterns:
            if not isinstance(pattern, URLPattern):
                walk(pattern, [*namespaces, pattern.namespace] if pattern.namespace else namespaces)
                continue
            view_class = getattr(pattern.callback, "view_class", None)
            if not view_class or not set(namespaces) & set(NAMESPACES):
                continue
            for method in ("post", "put", "patch", "delete"):
                if hasattr(view_class, method):
                    name = ":".join([*namespaces, pattern.name])
                    found.append(
                        pytest.param(name, dict(pattern.pattern.converters), method, id=f"{pattern.name}-{method}")
                    )

    walk(get_resolver(), [])
    return found


@pytest.fixture()
def inactive_organization(db):
    Organization.objects.filter(id=1).update(status=Organization.Status.INACTIVE)


@pytest.mark.parametrize("name, converters, method", _write_endpoints())
def test_members_cannot_change_anything(org_admin_client, inactive_organization, name, converters, method):
    short_name = name.rsplit(":", 1)[-1]
    if short_name in ALLOWED:
        pytest.skip("Does not change the organization")
    kwargs = {key: 1 if type(converter).__name__ == "IntConverter" else "x" for key, converter in converters.items()}

    response = getattr(org_admin_client, method)(
        reverse(name, kwargs=kwargs), data=json.dumps({"organization_id": 1}), content_type="application/json"
    )

    assert response.status_code == 403
    if (short_name, method) not in PLATFORM_ADMIN_ONLY:
        assert response.json() == {"error": INACTIVE_ORGANIZATION_ERROR}


def test_reading_and_platform_admins_are_not_restricted(org_admin_client, platform_admin_client, inactive_organization):
    url = reverse("django_email_learning:api_platform:newsletters_list", kwargs={"organization_id": 1})
    payload = json.dumps({"title": "News", "language": "en"})

    assert org_admin_client.get(url).status_code == 200
    assert org_admin_client.post(url, payload, content_type="application/json").status_code == 403
    assert platform_admin_client.post(url, payload, content_type="application/json").status_code == 201


def test_members_can_switch_away(org_admin_client, users, inactive_organization):
    other = Organization.objects.create(name="Other")
    OrganizationUser.objects.create(user=users["organization_admin"], organization=other, role="admin")

    response = org_admin_client.post(
        reverse("django_email_learning:api_platform:update_session"),
        json.dumps({"active_organization_id": other.id}),
        content_type="application/json",
    )

    assert response.status_code == 200


def _google_enrollment(course: Course) -> dict:
    return {"provider_and_purpose": "google_group_enrollment", "course_id": course.id}


def test_group_enrollment_cannot_be_started(org_admin_client, course, inactive_organization):
    response = org_admin_client.post(
        reverse("django_email_learning:oauth_integrations:sessions_view"),
        json.dumps({"handler": _google_enrollment(course)}),
        content_type="application/json",
    )

    assert response.status_code == 403
    assert response.json() == {"error": INACTIVE_ORGANIZATION_ERROR}


def test_group_enrollment_cannot_go_through_another_organization(
    org_admin_client, users, course, inactive_organization
):
    other = Organization.objects.create(name="Other")
    OrganizationUser.objects.create(user=users["organization_admin"], organization=other, role="admin")
    Session.objects.create(session_id="session", jwt_token=generate_jwt(_google_enrollment(course)))

    response = org_admin_client.post(
        reverse(
            "django_email_learning:api_platform:oauth_sessions_enroll",
            kwargs={"organization_id": other.id, "session_id": "session"},
        ),
        json.dumps({"groups": ["all"]}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert response.json() == {"error": "Course not found"}


def test_newsletters_take_no_new_subscribers(anonymous_client, inactive_organization):
    newsletter = Newsletter.objects.create(title="News", language="en", organization_id=1)
    url = reverse("django_email_learning:api_public:newsletter_subscribe", kwargs={"organization_id": 1})
    payload = json.dumps({"email": "reader@example.com", "newsletter_ids": [newsletter.id]})

    assert anonymous_client.post(url, payload, content_type="application/json").status_code == 400
    assert not NewsletterSubscriber.objects.exists()

    Organization.objects.filter(id=1).update(status=Organization.Status.ACTIVE)
    assert anonymous_client.post(url, payload, content_type="application/json").status_code == 200
