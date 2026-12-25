import re
from unittest.mock import patch

import pytest
from django.db import OperationalError
from django.urls import reverse

from django_email_learning.models import Organization


def test_home_page_links_to_the_first_public_organization(db, anonymous_client):
    Organization.objects.all().delete()
    Organization.objects.create(name="Private", slug="private", is_public=False)
    organization = Organization.objects.create(name="Open School", slug="open-school", is_public=True)

    response = anonymous_client.get(reverse("home"))

    assert response.status_code == 200
    assert f'href="{organization.get_public_path()}"' in response.content.decode()


def test_home_page_loads_before_the_database_is_migrated(anonymous_client):
    with patch("django_service.views.Organization.objects.filter", side_effect=OperationalError("no such table")):
        response = anonymous_client.get(reverse("home"))

    assert response.status_code == 200
    assert "make migrate" in response.content.decode()


def test_every_local_link_on_the_home_page_works(db, anonymous_client):
    html = anonymous_client.get(reverse("home")).content.decode()
    links = set(re.findall(r'<a [^>]*href="(/[^"]*)"', html))

    assert links
    for link in links:
        assert anonymous_client.get(link, follow=True).status_code == 200, link


@pytest.mark.parametrize("template", ["lesson", "quiz", "enrollment_verification"])
def test_email_preview_works_without_course_content(db, anonymous_client, template):
    response = anonymous_client.get(reverse("email_template_preview"), {"template": template})

    assert response.status_code == 200
