import pytest
from django.core.files.storage import default_storage
from django.test import override_settings
from django.urls import reverse

from django_email_learning.models import Enrollment, EnrollmentStatus, Learner, Organization, SocialLink


def get_url() -> str:
    return reverse("django_email_learning:api_platform:organizations_list")


def update_url(organization_id: int) -> str:
    return reverse(
        "django_email_learning:api_platform:organizations_detail",
        kwargs={"organization_id": organization_id},
    )


@pytest.fixture(autouse=True)
def second_organization(db):
    org = Organization(name="Second Org", description="The second organization")
    org.save()
    return org


def test_get_organizations_view_as_superadmin(superadmin_client):
    response = superadmin_client.get(get_url())
    assert response.status_code == 200
    assert len(response.json().get("organizations")) == 2


@pytest.mark.parametrize("client", ["viewer", "editor", "platform_admin"], indirect=True)
def test_get_organizations_view_as_organization_user(client):
    response = client.get(get_url())
    assert response.status_code == 200
    assert len(response.json().get("organizations")) == 1
    assert response.json().get("organizations")[0].get("name") != "Second Org"


@pytest.mark.parametrize("search", ["cond", "SECOND", "  org  "])
def test_search_matches_any_part_of_the_name(superadmin_client, search):
    Organization.objects.exclude(name="Second Org").update(name="Unrelated")
    response = superadmin_client.get(get_url(), {"search": search})
    assert [org["name"] for org in response.json()["organizations"]] == ["Second Org"]


def test_search_does_not_reveal_organizations_of_others(viewer_client):
    response = viewer_client.get(get_url(), {"search": "Second", "page": 1})
    assert response.json()["organizations"] == []
    assert response.json()["count"] == 0


def test_list_is_complete_without_pagination_params(superadmin_client):
    for i in range(25):
        Organization.objects.create(name=f"Org {i}", description="")
    data = superadmin_client.get(get_url()).json()
    assert len(data["organizations"]) == 27
    assert "page" not in data


def test_pagination_covers_every_organization_once(superadmin_client):
    for i in range(3):
        Organization.objects.create(name=f"Org {i}", description="")
    pages = [superadmin_client.get(get_url(), {"page": n, "page_size": 2}).json() for n in (1, 2, 3)]
    assert [len(page["organizations"]) for page in pages] == [2, 2, 1]
    assert [page["has_more"] for page in pages] == [True, True, False]
    assert all(page["count"] == 5 and page["total_pages"] == 3 for page in pages)
    ids = [org["id"] for page in pages for org in page["organizations"]]
    assert ids == list(Organization.objects.order_by("id").values_list("id", flat=True))


def test_pagination_applies_to_search_results(superadmin_client):
    for i in range(3):
        Organization.objects.create(name=f"North Academy {i}", description="")
    data = superadmin_client.get(get_url(), {"search": "academy", "page": 2, "page_size": 2}).json()
    assert [org["name"] for org in data["organizations"]] == ["North Academy 2"]
    assert data["count"] == 3


@pytest.mark.parametrize(
    "params, page, page_size",
    [
        ({"page": 99, "page_size": 1}, 2, 1),
        ({"page": "abc"}, 1, 20),
        ({"page_size": "abc"}, 1, 20),
        ({"page_size": 0}, 1, 1),
        ({"page_size": 5000}, 1, 100),
    ],
)
def test_pagination_tolerates_invalid_params(superadmin_client, params, page, page_size):
    response = superadmin_client.get(get_url(), params)
    assert response.status_code == 200
    assert response.json()["page"] == page
    assert response.json()["page_size"] == page_size


def test_get_organizations_view_as_anonymous(anonymous_client):
    response = anonymous_client.get(get_url())
    assert response.status_code == 401


def test_post_organizations_view_as_superadmin(superadmin_client):
    payload = {
        "name": "New Org",
        "description": "A newly created organization",
        "social_links": [
            {"platform": "website", "url": "https://new-org.example.com"},
            {"platform": "linkedin", "url": "https://www.linkedin.com/company/new-org"},
            {"platform": "youtube", "url": "https://www.youtube.com/@new-org"},
        ],
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert response.json().get("name") == "New Org"
    assert sorted(response.json().get("social_links"), key=lambda link: link["platform"]) == sorted(
        payload["social_links"], key=lambda link: link["platform"]
    )


def test_post_organizations_view_accepts_new_social_link_platforms(superadmin_client):
    payload = {
        "name": "New Platforms Org",
        "description": "Covers the newly added social link platforms",
        "social_links": [
            {"platform": "facebook", "url": "https://facebook.com/new-org"},
            {"platform": "instagram", "url": "https://instagram.com/new-org"},
            {"platform": "tiktok", "url": "https://tiktok.com/@new-org"},
            {"platform": "x", "url": "https://x.com/new-org"},
            {"platform": "whatsapp", "url": "https://whatsapp.com/channel/new-org"},
            {"platform": "telegram", "url": "https://t.me/new-org"},
            {"platform": "substack", "url": "https://new-org.substack.com"},
        ],
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert sorted(response.json().get("social_links"), key=lambda link: link["platform"]) == sorted(
        payload["social_links"], key=lambda link: link["platform"]
    )


def test_post_organizations_view_rejects_invalid_social_link_platform(superadmin_client):
    payload = {
        "name": "Invalid Platform Org",
        "description": "Should be rejected",
        "social_links": [{"platform": "myspace", "url": "https://myspace.com/new-org"}],
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 400


@pytest.mark.parametrize(
    "name",
    ["Visit https://spam.example", "Acme\nInc", "A" * 61],
)
def test_post_organizations_view_rejects_unsafe_name(superadmin_client, name):
    response = superadmin_client.post(
        get_url(),
        data={"name": name, "description": "x"},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_update_organizations_view_rejects_unsafe_name(superadmin_client):
    response = superadmin_client.post(
        update_url(1),
        data={"name": "http://evil.com"},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_create_organization_strips_html_from_description(superadmin_client):
    payload = {
        "name": "Scripted Org",
        "description": "Nice org<script>alert(document.cookie)</script>",
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert "<script>" not in response.json()["description"]


def test_update_organization_strips_html_from_description(superadmin_client):
    payload = {"description": 'Hijacked description <img src=x onerror="alert(1)">'}
    response = superadmin_client.post(update_url(1), data=payload, content_type="application/json")
    assert response.status_code == 200
    assert "onerror" not in response.json()["description"]
    assert "Hijacked description" in Organization.objects.get(id=1).description


def test_post_organizations_view_optional_social_fields(superadmin_client):
    payload = {"name": "Optional Org", "description": "Optional fields omitted"}

    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")

    assert response.status_code == 201
    assert response.json().get("social_links") == []

    organization = Organization.objects.get(id=response.json()["id"])
    assert organization.social_links.count() == 0


@pytest.fixture
def existing_logo_path():
    with override_settings(STORAGES={"default": {"BACKEND": "django.core.files.storage.InMemoryStorage"}}):
        logo_path = "test_logo.png"
        with default_storage.open(logo_path, "w") as f:
            f.write("dummy image content")
        yield logo_path


def test_create_organization_for_existing_logo_file(superadmin_client, existing_logo_path):
    # Create a dummy logo file in the default storage
    payload = {
        "name": "OrgName",
        "description": "Organization with existing logo file",
        "logo": existing_logo_path,
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert response.json().get("name") == "OrgName"
    assert response.json().get("logo").endswith(f"/{existing_logo_path}")


@pytest.mark.parametrize("client", ["viewer", "editor"], indirect=True)
def test_post_organizations_view_as_organization_user(client):
    payload = {"name": "Another Org", "description": "Should not be created"}
    response = client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 403


def test_post_organizations_view_as_anonymous(anonymous_client):
    payload = {"name": "Anonymous Org", "description": "Should not be created"}
    response = anonymous_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 401


def test_update_organizations_view(superadmin_client, existing_logo_path):
    organization = Organization.objects.first()
    initial_name = organization.name
    initial_description = organization.description
    initial_logo = organization.logo
    initial_social_links = list(organization.social_links.values("platform", "url"))
    payload = {
        "name": "Updated Org",
        "description": "Updated description",
        "logo": existing_logo_path,
        "social_links": [
            {"platform": "website", "url": "https://updated-org.example.com"},
            {"platform": "linkedin", "url": "https://www.linkedin.com/company/updated-org"},
            {"platform": "youtube", "url": "https://www.youtube.com/@updated-org"},
        ],
    }
    response = superadmin_client.post(update_url(organization.id), data=payload, content_type="application/json")
    assert response.status_code == 200

    assert response.json().get("name") == "Updated Org"
    assert response.json().get("description") == "Updated description"
    assert response.json().get("logo").endswith(f"/{existing_logo_path}")
    assert sorted(response.json().get("social_links"), key=lambda link: link["platform"]) == sorted(
        payload["social_links"], key=lambda link: link["platform"]
    )
    assert response.json().get("name") != initial_name
    assert response.json().get("description") != initial_description
    assert response.json().get("logo") != initial_logo
    assert response.json().get("social_links") != initial_social_links


def test_update_organizations_view_optional_social_fields(superadmin_client):
    organization = Organization.objects.first()
    SocialLink.objects.create(organization=organization, platform="website", url="https://existing-org.example.com")
    SocialLink.objects.create(
        organization=organization, platform="linkedin", url="https://www.linkedin.com/company/existing-org"
    )
    SocialLink.objects.create(
        organization=organization, platform="youtube", url="https://www.youtube.com/@existing-org"
    )

    payload = {
        "name": "Renamed Org",
        "description": "Updated without changing social links",
    }

    response = superadmin_client.post(update_url(organization.id), data=payload, content_type="application/json")

    assert response.status_code == 200
    expected_social_links = sorted(
        [{"platform": link.platform, "url": link.url} for link in organization.social_links.all()],
        key=lambda link: link["platform"],
    )
    assert sorted(response.json().get("social_links"), key=lambda link: link["platform"]) == expected_social_links

    organization.refresh_from_db()
    assert organization.social_links.count() == 3


@pytest.mark.parametrize("client", ["viewer", "editor", "instructor"], indirect=True)
def test_edit_organization_forbidden_for_non_admin_roles(client):
    payload = {"name": "Updated Org", "description": "Updated description"}
    response = client.post(update_url(1), data=payload, content_type="application/json")
    assert response.status_code == 403


def test_edit_organization_allowed_for_org_admin(org_admin_client):
    payload = {"name": "Org Admin Updated", "description": "Updated by org admin"}
    response = org_admin_client.post(update_url(1), data=payload, content_type="application/json")
    assert response.status_code == 200
    assert response.json().get("name") == "Org Admin Updated"


def test_edit_organization_forbidden_for_org_admin_of_different_org(org_admin_client, second_organization):
    payload = {"name": "Should Fail", "description": "Wrong org"}
    response = org_admin_client.post(
        update_url(second_organization.id),
        data=payload,
        content_type="application/json",
    )
    assert response.status_code == 403


def test_delete_organization(superadmin_client):
    organization = Organization.objects.first()
    response = superadmin_client.delete(update_url(organization.id))
    assert response.status_code == 200
    assert not Organization.objects.filter(id=organization.id).exists()


@pytest.mark.parametrize("client", ["viewer", "editor"], indirect=True)
def test_delete_organization_requires_platform_admin_or_superadmin(client):
    organization = Organization.objects.first()
    response = client.delete(update_url(organization.id))
    assert response.status_code == 403


def test_create_private_organization(superadmin_client):
    payload = {
        "name": "Private Org",
        "description": "This organization is private",
        "is_public": False,
    }
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert response.json().get("is_public") is False


def test_update_organization_to_private(superadmin_client):
    organization = Organization.objects.first()
    assert organization.is_public is True
    payload = {
        "name": organization.name,
        "description": organization.description,
        "is_public": False,
    }
    response = superadmin_client.post(update_url(organization.id), data=payload, content_type="application/json")
    assert response.status_code == 200
    assert response.json().get("is_public") is False

    organization.refresh_from_db()
    assert organization.is_public is False


def test_get_single_organization_includes_public_url(org_admin_client):
    organization = Organization.objects.get(id=1)

    response = org_admin_client.get(update_url(organization.id))

    assert response.status_code == 200
    assert response.json().get("public_url").endswith(f"/public/@{organization.slug}/")


def test_get_single_organization_includes_public_url_for_private_organization(org_admin_client):
    organization = Organization.objects.get(id=1)
    organization.is_public = False
    organization.save()

    response = org_admin_client.get(update_url(organization.id))

    assert response.status_code == 200
    # The URL is always computed; the frontend is responsible for only linking to it
    # when is_public is true, since the public page itself 404s for private orgs.
    assert response.json().get("is_public") is False
    assert response.json().get("public_url").endswith(f"/public/@{organization.slug}/")


def test_can_enroll_learner_reflects_cap(org_admin_client, settings, course):
    organization = Organization.objects.get(id=1)

    response = org_admin_client.get(update_url(organization.id))
    assert response.status_code == 200
    assert response.json().get("can_enroll_learner") is True

    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "LEARNERS": {"MAX_LEARNERS_PER_ORGANIZATION": 1},
    }
    learner = Learner.objects.create(email="learner@example.com", organization=organization)
    Enrollment.objects.create(learner=learner, course=course, status=EnrollmentStatus.ACTIVE)

    response = org_admin_client.get(update_url(organization.id))
    assert response.status_code == 200
    assert response.json().get("can_enroll_learner") is False


def test_create_organization_defaults_brand_color(superadmin_client):
    response = superadmin_client.post(
        get_url(),
        data={"name": "Brand Color Default Org", "description": "desc"},
        content_type="application/json",
    )
    assert response.status_code == 201
    assert response.json().get("brand_color") == "#4A5EC0"


def test_create_organization_with_custom_brand_color(superadmin_client):
    response = superadmin_client.post(
        get_url(),
        data={"name": "Brand Color Custom Org", "description": "desc", "brand_color": "#112233"},
        content_type="application/json",
    )
    assert response.status_code == 201
    assert response.json().get("brand_color") == "#112233"


def test_create_organization_rejects_invalid_brand_color(superadmin_client):
    response = superadmin_client.post(
        get_url(),
        data={"name": "Bad Brand Color Org", "description": "desc", "brand_color": "not-a-color"},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_update_organization_brand_color(superadmin_client):
    organization = Organization.objects.first()
    response = superadmin_client.post(
        update_url(organization.id),
        data={"brand_color": "#654321"},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json().get("brand_color") == "#654321"
    organization.refresh_from_db()
    assert organization.brand_color == "#654321"


def test_update_organization_rejects_invalid_brand_color(superadmin_client):
    organization = Organization.objects.first()
    response = superadmin_client.post(
        update_url(organization.id),
        data={"brand_color": "nope"},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_create_organization_uses_the_default_timezone(superadmin_client, settings):
    settings.TIME_ZONE = "Europe/London"
    response = superadmin_client.post(
        get_url(), data={"name": "Timezone Default Org", "description": "desc"}, content_type="application/json"
    )
    assert response.status_code == 201
    assert response.json()["timezone"] == ""
    assert response.json()["effective_timezone"] == "Europe/London"


def test_create_organization_with_timezone(superadmin_client):
    response = superadmin_client.post(
        get_url(),
        data={"name": "Timezone Org", "description": "desc", "timezone": "Asia/Tokyo"},
        content_type="application/json",
    )
    assert response.status_code == 201
    assert response.json()["timezone"] == "Asia/Tokyo"
    assert response.json()["effective_timezone"] == "Asia/Tokyo"


@pytest.mark.parametrize("timezone", ["Mars/Phobos", "europe/amsterdam", "../etc/passwd", "+02:00", "Factory", " "])
def test_invalid_timezone_is_rejected(superadmin_client, timezone):
    organization = Organization.objects.first()
    created = superadmin_client.post(
        get_url(), data={"name": "Bad", "description": "d", "timezone": timezone}, content_type="application/json"
    )
    updated = superadmin_client.post(
        update_url(organization.id), data={"timezone": timezone}, content_type="application/json"
    )
    assert created.status_code == 400
    assert updated.status_code == 400
    assert "Enter a valid timezone name" in updated.json()["error"]
    organization.refresh_from_db()
    assert organization.timezone == ""


@pytest.mark.parametrize("cleared", ["", None])
def test_update_organization_sets_keeps_and_clears_timezone(org_admin_client, cleared):
    organization = Organization.objects.get(id=1)

    def update(**data):
        response = org_admin_client.post(update_url(organization.id), data=data, content_type="application/json")
        assert response.status_code == 200
        organization.refresh_from_db()
        return response.json()

    assert update(timezone="Europe/Amsterdam")["effective_timezone"] == "Europe/Amsterdam"
    assert organization.timezone == "Europe/Amsterdam"

    assert update(brand_color="#654321")["timezone"] == "Europe/Amsterdam"
    assert organization.timezone == "Europe/Amsterdam"

    assert update(timezone=cleared)["effective_timezone"] == "UTC"
    assert organization.timezone == ""


def test_organizations_are_active_by_default(superadmin_client):
    response = superadmin_client.post(get_url(), data={"name": "New Org"}, content_type="application/json")
    assert response.status_code == 201
    assert response.json()["status"] == "active"


def test_create_and_activate_inactive_organization(superadmin_client):
    payload = {"name": "Inactive Org", "status": "inactive"}
    response = superadmin_client.post(get_url(), data=payload, content_type="application/json")
    assert response.status_code == 201
    assert response.json()["status"] == "inactive"

    organization = Organization.objects.get(id=response.json()["id"])
    assert organization.status == Organization.Status.INACTIVE

    response = superadmin_client.post(
        update_url(organization.id), data={"status": "active"}, content_type="application/json"
    )
    assert response.status_code == 200
    assert response.json()["status"] == "active"
    organization.refresh_from_db()
    assert organization.status == Organization.Status.ACTIVE


def test_update_without_status_keeps_inactive(superadmin_client, second_organization):
    Organization.objects.filter(id=second_organization.id).update(status=Organization.Status.INACTIVE)
    response = superadmin_client.post(
        update_url(second_organization.id), data={"name": "Renamed"}, content_type="application/json"
    )
    assert response.json()["status"] == "inactive"


def test_invalid_status_is_rejected(superadmin_client, second_organization):
    for url in (get_url(), update_url(second_organization.id)):
        response = superadmin_client.post(
            url, data={"name": "Org", "status": "archived"}, content_type="application/json"
        )
        assert response.status_code == 400


@pytest.mark.parametrize(
    "params, names",
    [
        ({"status": "inactive"}, ["Second Org"]),
        ({"status": "active"}, ["First Org"]),
        ({"status": "inactive", "search": "first", "page": 1}, []),
        ({}, ["First Org", "Second Org"]),
        ({"status": "unknown"}, ["First Org", "Second Org"]),
    ],
)
def test_filter_by_status(superadmin_client, second_organization, params, names):
    Organization.objects.exclude(id=second_organization.id).update(name="First Org")
    Organization.objects.filter(id=second_organization.id).update(status=Organization.Status.INACTIVE)
    response = superadmin_client.get(get_url(), params)
    assert [org["name"] for org in response.json()["organizations"]] == names


def test_only_platform_admins_can_change_the_status(org_admin_client, platform_admin_client):
    def update(client, status):
        return client.post(
            update_url(1), data={"name": "Renamed", "status": status}, content_type="application/json"
        ).status_code

    assert update(org_admin_client, "active") == 200
    assert update(org_admin_client, "inactive") == 403
    assert Organization.objects.get(id=1).status == Organization.Status.ACTIVE

    assert update(platform_admin_client, "inactive") == 200
    assert update(org_admin_client, "active") == 403
    assert Organization.objects.get(id=1).status == Organization.Status.INACTIVE

    assert update(platform_admin_client, "active") == 200
