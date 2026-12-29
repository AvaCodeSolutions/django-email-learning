import re
from pathlib import Path

from django.urls import reverse

from django_email_learning.models import ContentDelivery
from django_email_learning.services import jwt_service

URL = reverse("django_email_learning:personalised:assignment_public_view")
PAGE = Path(__file__).parents[3] / "frontend/personalised/assignment_public/Assignment.jsx"


def test_assignment_public_view_valid_token(active_enrollment, course_assignment_content, anonymous_client):
    course_assignment_content.is_published = True
    course_assignment_content.save()

    content_delivery = ContentDelivery.objects.create(
        enrollment=active_enrollment,
        course_content=course_assignment_content,
    )

    token = jwt_service.generate_jwt(
        {
            "delivery_id": content_delivery.id,
            "delivery_hash": content_delivery.hash_value,
        }
    )

    response = anonymous_client.get(f"{URL}?token={token}")

    assert response.status_code == 200
    assert "assignment" in response.context["appContext"]

    assignment = response.context["appContext"]["assignment"]
    assert assignment["id"] == content_delivery.course_content.assignment.id


def test_assignment_public_view_invalid_token(anonymous_client):
    response = anonymous_client.get(f"{URL}?token=invalidtoken")

    assert response.status_code == 400
    assert "The link is not valid" in response.content.decode()


def test_assignment_public_view_provides_every_message_the_page_reads(
    active_enrollment, course_assignment_content, anonymous_client
):
    course_assignment_content.is_published = True
    course_assignment_content.save()
    delivery = ContentDelivery.objects.create(enrollment=active_enrollment, course_content=course_assignment_content)
    token = jwt_service.generate_jwt({"delivery_id": delivery.id, "delivery_hash": delivery.hash_value})

    response = anonymous_client.get(URL, {"token": token})

    read_by_page = set(re.findall(r"localeMessages\.(\w+)", PAGE.read_text()))
    read_by_page.remove("error")  # Only shown with an errorMessage, which this response does not have.
    provided = response.context["appContext"]["localeMessages"]
    assert read_by_page - provided.keys() == set()
