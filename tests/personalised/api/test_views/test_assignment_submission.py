import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from django_email_learning.models import AssignmentSubmission, ContentDelivery
from django_email_learning.services import jwt_service

URL = reverse("django_email_learning:api_personalised:assignment_submission")


def test_assignment_submission_api_valid_token(active_enrollment, course_assignment_content, anonymous_client):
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

    response = anonymous_client.post(
        URL,
        data={
            "token": token,
            "text_submission": "My assignment answer",
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    assert "message" in response.json()

    submission = AssignmentSubmission.objects.get(delivery=content_delivery)
    assert submission.text_submission == "My assignment answer"


def test_assignment_submission_api_invalid_token(active_enrollment, course_assignment_content, anonymous_client):
    ContentDelivery.objects.create(
        enrollment=active_enrollment,
        course_content=course_assignment_content,
    )

    response = anonymous_client.post(
        URL,
        data={
            "token": "Invalid",
            "text_submission": "My assignment answer",
        },
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "Invalid token" in response.json()["error"]


@pytest.fixture()
def private_storage(tmp_path, monkeypatch):
    storage = FileSystemStorage(location=tmp_path)
    monkeypatch.setattr("django_email_learning.models.submissions.PRIVATE_FILE_STORAGE", storage)
    monkeypatch.setattr("django_email_learning.personalised.api.views.PRIVATE_FILE_STORAGE", storage)
    return storage


@pytest.fixture()
def delivery(active_enrollment, course_assignment_content):
    return ContentDelivery.objects.create(enrollment=active_enrollment, course_content=course_assignment_content)


def token_for(delivery) -> str:
    return jwt_service.generate_jwt({"delivery_id": delivery.id, "delivery_hash": delivery.hash_value})


def upload(client, delivery, content: bytes) -> str:
    response = client.post(
        reverse("django_email_learning:api_personalised:file_upload"),
        data={"token": token_for(delivery), "file": SimpleUploadedFile("my essay.txt", content)},
    )
    assert response.status_code == 201
    return response.json()["file_path"]


def submit(client, delivery, file_path):
    return client.post(
        URL,
        data={"token": token_for(delivery), "text_submission": "See file", "file_path": file_path},
        content_type="application/json",
    )


def test_submitting_an_uploaded_file_moves_it(private_storage, delivery, anonymous_client):
    file_path = upload(anonymous_client, delivery, b"my work")

    assert submit(anonymous_client, delivery, file_path).status_code == 200

    stored = AssignmentSubmission.objects.get(delivery=delivery).file_submission.name
    assert private_storage.open(stored).read() == b"my work"
    assert not private_storage.exists(file_path)


def test_resubmitting_a_file_with_the_same_name_replaces_the_submission(private_storage, delivery, anonymous_client):
    submit(anonymous_client, delivery, upload(anonymous_client, delivery, b"first version"))
    AssignmentSubmission.objects.filter(delivery=delivery).update(
        status=AssignmentSubmission.SubmissionStatus.REQUESTING_CHANGES
    )

    response = submit(anonymous_client, delivery, upload(anonymous_client, delivery, b"second version"))

    assert response.status_code == 200
    stored = AssignmentSubmission.objects.get(delivery=delivery).file_submission.name
    assert private_storage.open(stored).read() == b"second version"


@pytest.mark.parametrize(
    "file_path",
    [
        "organizations/2/assignments/7/essay.txt",
        "learner_photos/face.png",
        "uploads/20260101/2/{delivery_id}/essay.txt",
        "uploads/20260101/{organization_id}/999999/essay.txt",
        "uploads/20260101/{organization_id}/{delivery_id}/../../../../organizations/2/essay.txt",
    ],
)
def test_file_that_is_not_the_deliverys_own_upload_is_rejected(private_storage, delivery, anonymous_client, file_path):
    file_path = file_path.format(delivery_id=delivery.id, organization_id=delivery.enrollment.course.organization_id)
    stored = private_storage.save(file_path.split("../")[-1], ContentFile(b"private"))

    response = submit(anonymous_client, delivery, file_path)

    assert response.status_code == 400
    assert "File does not exist" in response.json()["error"]
    assert private_storage.exists(stored)
    assert not AssignmentSubmission.objects.filter(delivery=delivery).exists()


@pytest.mark.parametrize("name", ["missing.txt", ".."])
def test_missing_file_is_rejected(private_storage, delivery, anonymous_client, name):
    own_folder = upload(anonymous_client, delivery, b"x").rsplit("/", 1)[0]
    response = submit(anonymous_client, delivery, f"{own_folder}/{name}")
    assert response.status_code == 400
    assert "File does not exist" in response.json()["error"]


def test_non_text_file_path_is_rejected(private_storage, delivery, anonymous_client):
    response = submit(anonymous_client, delivery, ["essay.txt"])
    assert response.status_code == 400
    assert "File does not exist" in response.json()["error"]


def test_file_over_the_size_limit_is_rejected(private_storage, delivery, anonymous_client, monkeypatch):
    file_path = upload(anonymous_client, delivery, b"x")
    monkeypatch.setattr(private_storage, "size", lambda name: 10 * 1024 * 1024 + 1)

    response = submit(anonymous_client, delivery, file_path)

    assert response.status_code == 400
    assert "10 MB" in response.json()["error"]
