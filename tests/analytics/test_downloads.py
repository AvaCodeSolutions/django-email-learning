import csv
import email
import io
from email.policy import default

import pytest
from django.urls import reverse

from django_email_learning.analytics.downloads import csv_response
from django_email_learning.models import ContentDelivery, Learner, Newsletter, NewsletterSubscriber
from django_email_learning.services.defaults.imap_interface import ImapInterface
from tests.analytics.test_views import make_delivered_schedule, url

FORMULA_EMAIL = "=cmd|calc!a0@x.co"


def read_rows(response) -> list[list[str]]:
    return list(csv.reader(io.StringIO(response.content.decode(), newline="")))


@pytest.mark.parametrize(
    "value",
    ["=1+1", "+1", "-1+1", "@SUM(A1)", "\t=1+1", "\r=1+1", "\n=1+1", " =1+1", "\tplain", "＝1+1", "＋1", "－1", "＠A1"],
)
def test_csv_response_neutralizes_formula_like_text(value):
    response = csv_response("report.csv", ["Value"], [[value]])

    assert read_rows(response) == [["Value"], [f"'{value}"]]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("learner@example.com", "learner@example.com"),
        ("a=b", "a=b"),
        ("", ""),
        (" padded", " padded"),
        (-5, "-5"),
        (-1.5, "-1.5"),
        (None, ""),
        (True, "True"),
    ],
)
def test_csv_response_leaves_other_values_unchanged(value, expected):
    response = csv_response("report.csv", ["Value", "Other"], [[value, "x"]])

    assert read_rows(response)[1] == [expected, "x"]


def test_formula_sender_address_from_imap_is_neutralized_in_learner_progress(
    org_admin_client, course, course_lesson_content
):
    course.enabled = True
    course.save()
    message = email.message_from_string(
        f"From: {FORMULA_EMAIL}\nSubject: enroll {course.slug}\n\nHello", policy=default
    )

    ImapInterface().handle_email_message(message, course.imap_connection)

    assert Learner.objects.filter(email=FORMULA_EMAIL).exists()
    rows = read_rows(org_admin_client.get(url("download_learner_progress")))
    assert [row[0] for row in rows[1:]] == [f"'{FORMULA_EMAIL}"]


def test_delivery_log_neutralizes_formulas(org_admin_client, active_enrollment, course_lesson_content):
    learner = active_enrollment.learner
    learner.email = FORMULA_EMAIL
    learner.save()
    delivery = ContentDelivery.objects.create(enrollment=active_enrollment, course_content=course_lesson_content)
    make_delivered_schedule(delivery)

    rows = read_rows(org_admin_client.get(url("download_delivery_log")))

    assert rows[1][0] == f"'{FORMULA_EMAIL}"


def test_completion_summary_neutralizes_formulas(org_admin_client, active_enrollment):
    course = active_enrollment.course
    course.title = "=1+1"
    course.save()

    rows = read_rows(org_admin_client.get(url("download_completion_summary")))

    assert rows[1][0] == "'=1+1"


def test_newsletter_subscribers_export_neutralizes_formulas(superadmin_client):
    newsletter = Newsletter.objects.create(title="Weekly", organization_id=1)
    NewsletterSubscriber.objects.create(newsletter=newsletter, email=FORMULA_EMAIL)

    response = superadmin_client.get(
        reverse(
            "django_email_learning:api_platform:newsletter_subscribers_csv",
            kwargs={"organization_id": 1, "newsletter_id": newsletter.id},
        )
    )

    assert read_rows(response)[1][1] == f"'{FORMULA_EMAIL}"
