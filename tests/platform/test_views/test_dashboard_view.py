from datetime import timedelta

import pytest
from django.conf.global_settings import LANGUAGES
from django.test import Client
from django.urls import reverse


def get_url() -> str:
    return reverse("django_email_learning:platform:root")


def test_anonymous_user_redirects_to_login(anonymous_client):
    response = anonymous_client.get(get_url())
    assert response.status_code == 302
    assert "/login/" in response.url


def test_fresh_login_with_no_session_organization_does_not_403(db, users):
    """
    Regression test: hitting the root Dashboard immediately after login (before any
    other page has seeded request.session["active_organization_id"]) must not 403.
    Dashboard has no URL-provided organization_id, so it must not be gated by a
    decorator that only reads the session rather than resolving it the same way
    get_or_set_active_organization does.
    """
    client = Client()
    client.force_login(users["editor_user"])

    response = client.get(get_url())

    assert response.status_code == 200


@pytest.mark.parametrize(
    "client,role",
    [
        ("superadmin", "admin"),
        ("platform_admin", "admin"),
        ("editor", "editor"),
        ("viewer", "viewer"),
    ],
    indirect=["client"],
)
def test_authenticated_user_access_dashboard(client, role):
    response = client.get(get_url())
    assert response.status_code == 200
    assert response.context["appContext"]["userRole"] == role


def test_context_values(superadmin_client):
    response = superadmin_client.get(get_url())
    assert response.status_code == 200
    assert "apiBaseUrl" in response.context["appContext"]
    assert "platformBaseUrl" in response.context["appContext"]
    assert "activeOrganizationId" in response.context
    assert response.context["appContext"]["languageOptions"] == [
        {"value": code, "label": name} for code, name in LANGUAGES
    ]
    assert response.context["page_title"] == "Dashboard"


def test_dashboard_setup_all_incomplete_for_brand_new_organization_state(org_admin_client, db):
    from django_email_learning.models import Course, OrganizationUser

    Course.objects.filter(organization_id=1).delete()
    OrganizationUser.objects.filter(organization_id=1).exclude(role="admin").delete()

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    setup = response.context["appContext"]["dashboardSetup"]
    assert setup["hasCourse"] is False
    assert setup["profileComplete"] is False


def _setup(client):
    return client.get(get_url()).context["appContext"]["dashboardSetup"]


def _launch_steps(client):
    setup = _setup(client)
    return [setup[key] for key in ("hasCourse", "hasPublishedContent", "hasOpenCourse", "hasEnrollment")]


def test_launch_steps_follow_a_course_to_its_first_learner(org_admin_client, course, course_lesson_content, learner):
    from django_email_learning.models import Course, Enrollment

    Course.objects.exclude(id=course.id).delete()
    Course.objects.filter(id=course.id).update(enabled=False)
    course_lesson_content.is_published = False
    course_lesson_content.save()
    assert _launch_steps(org_admin_client) == [True, False, False, False]

    course_lesson_content.is_published = True
    course_lesson_content.save()
    assert _launch_steps(org_admin_client) == [True, True, False, False]

    Course.objects.filter(id=course.id).update(enabled=True)
    assert _launch_steps(org_admin_client) == [True, True, True, False]

    Enrollment.objects.create(learner=learner, course=course)
    assert _launch_steps(org_admin_client) == [True, True, True, True]


def test_launch_steps_stay_done_after_the_course_closes(org_admin_client, enrollment):
    from django_email_learning.models import Course

    Course.objects.update(enabled=False)

    assert _launch_steps(org_admin_client) == [True, True, True, True]


def test_next_course_is_the_one_closest_to_its_first_learner(org_admin_client, course, course_lesson_content):
    from django_email_learning.models import Course

    course_lesson_content.is_published = True
    course_lesson_content.save()
    Course.objects.filter(id=course.id).update(enabled=False)
    Course.objects.create(title="Newer draft", slug="newer-draft", organization_id=course.organization_id)

    assert _setup(org_admin_client)["nextCourseId"] == course.id


def test_launch_steps_ignore_other_organizations(org_admin_client, course):
    from django_email_learning.models import Course, Organization

    Course.objects.filter(organization_id=1).delete()
    other = Organization.objects.create(name="Other")
    Course.objects.create(title="Elsewhere", slug="elsewhere", organization=other, enabled=True)

    assert _launch_steps(org_admin_client) == [False, False, False, False]
    assert _setup(org_admin_client)["nextCourseId"] is None


def test_dashboard_stats_present(org_admin_client):
    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    stats = response.context["appContext"]["dashboardStats"]
    assert "activeCourses" in stats
    assert "enrolledLearners" in stats
    assert "newsletterSubscribers" in stats


def test_greeting_name_uses_org_user_display_name(instructor_client):
    response = instructor_client.get(get_url())

    assert response.status_code == 200
    assert response.context["appContext"]["greetingName"] == "Instructor Name"


def test_greeting_name_is_none_without_display_name(editor_client):
    response = editor_client.get(get_url())

    assert response.status_code == 200
    assert response.context["appContext"]["greetingName"] is None


def test_default_dashboard_sections_when_not_configured(org_admin_client, settings):
    settings.DJANGO_EMAIL_LEARNING = {**settings.DJANGO_EMAIL_LEARNING, "DASHBOARD": {}}

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    assert response.context["appContext"]["dashboardSections"] == [
        "needs_attention",
        "setup_progress",
        "overview",
        "courses",
        "quick_actions",
        "sponsor",
    ]


def test_configured_dashboard_sections_override_the_default_order(org_admin_client, settings):
    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "DASHBOARD": {"SECTIONS": ["quick_actions", "custom_component:promo", "overview"]},
    }

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    assert response.context["appContext"]["dashboardSections"] == [
        "quick_actions",
        "custom_component:promo",
        "overview",
    ]


def test_dashboard_custom_components_only_includes_referenced_names(org_admin_client, settings):
    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "DASHBOARD": {
            "SECTIONS": ["custom_component:promo", "quick_actions"],
            "CUSTOM_COMPONENTS": {
                "promo": {"componentTag": "<promo-banner></promo-banner>"},
                "unreferenced": {"componentTag": "<other-widget></other-widget>"},
            },
        },
    }

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    components = response.context["appContext"]["dashboardCustomComponents"]
    assert list(components.keys()) == ["promo"]
    assert components["promo"] == {"componentTag": "<promo-banner></promo-banner>"}


def test_dashboard_custom_component_referenced_but_not_configured_is_omitted(org_admin_client, settings):
    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "DASHBOARD": {"SECTIONS": ["custom_component:missing", "quick_actions"]},
    }

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    assert response.context["appContext"]["dashboardCustomComponents"] == {}


def test_dashboard_custom_component_assets_are_injected_into_the_page(org_admin_client, settings):
    settings.DJANGO_EMAIL_LEARNING = {
        **settings.DJANGO_EMAIL_LEARNING,
        "DASHBOARD": {
            "SECTIONS": ["custom_component:promo"],
            "CUSTOM_COMPONENTS": {
                "promo": {
                    "componentTag": "<promo-banner></promo-banner>",
                    "styleUrl": "/static/promo.css",
                    "scriptUrl": "/static/promo.js",
                },
            },
        },
    }

    response = org_admin_client.get(get_url())

    assert response.status_code == 200
    assert response.context["navbarComponentStyleUrls"] == ["/static/promo.css"]
    assert response.context["navbarComponentScriptUrls"] == ["/static/promo.js"]
    content = response.content.decode()
    assert 'href="/static/promo.css"' in content
    assert '<script src="/static/promo.js"></script>' in content


def _tasks(client):
    return client.get(get_url()).context["appContext"]["dashboardTasks"]


def _enroll_days_ago(course, email, days):
    from django.utils import timezone

    from django_email_learning.models import Enrollment, Learner

    learner = Learner.objects.create(email=email, organization_id=course.organization_id)
    enrollment = Enrollment.objects.create(learner=learner, course=course)
    Enrollment.objects.filter(id=enrollment.id).update(enrolled_at=timezone.now() - timedelta(days=days))


@pytest.fixture()
def pending_submission(active_enrollment, course_assignment_content):
    from django_email_learning.models import AssignmentSubmission, ContentDelivery

    delivery = ContentDelivery.objects.create(
        enrollment=active_enrollment, course_content=course_assignment_content, hash_value="hash"
    )
    return AssignmentSubmission.objects.create(delivery=delivery, text_submission="Done")


def test_pending_assignments_are_a_task_for_those_who_can_review(
    instructor_client, editor_client, viewer_client, pending_submission, course
):
    (task,) = _tasks(instructor_client)
    assert (task["kind"], task["courseId"]) == ("review", course.id)
    assert task["title"] == "1 assignment is waiting for review"
    assert course.title in task["description"]

    assert _tasks(editor_client) == []
    assert _tasks(viewer_client) == []


def test_reviewed_assignments_are_not_a_task(instructor_client, pending_submission):
    type(pending_submission).objects.update(status="approved")

    assert _tasks(instructor_client) == []


def test_unconfirmed_learners_are_a_task_between_a_day_and_a_month(instructor_client, editor_client, course):
    _enroll_days_ago(course, "just-now@example.com", 0)
    _enroll_days_ago(course, "long-ago@example.com", 60)
    assert _tasks(instructor_client) == []

    _enroll_days_ago(course, "recent@example.com", 3)
    (task,) = _tasks(instructor_client)
    assert task["kind"] == "unconfirmed"
    assert task["title"].startswith("1 learner ")
    assert _tasks(editor_client) == []


def test_only_never_opened_courses_with_content_are_ready_to_enable(
    editor_client, viewer_client, course, lesson, active_enrollment
):
    from django_email_learning.models import Course, CourseContent

    def make_course(slug, published):
        new = Course.objects.create(title=slug, slug=slug, organization_id=course.organization_id)
        CourseContent.objects.create(
            course=new, priority=1, type="lesson", lesson=lesson, waiting_period=60, is_published=published
        )
        return new

    # `course` is disabled too, but has had a learner.
    CourseContent.objects.create(
        course=course, priority=9, type="lesson", lesson=lesson, waiting_period=60, is_published=True
    )
    make_course("draft", published=False)
    ready = make_course("ready", published=True)

    assert [(task["kind"], task["courseId"]) for task in _tasks(editor_client)] == [("ready_course", ready.id)]
    assert _tasks(viewer_client) == []


def test_course_progress(org_admin_client, course, enrollments_factory):
    from django_email_learning.models import Course, EnrollmentStatus

    enrollments_factory(course, EnrollmentStatus.COMPLETED, 2)
    enrollments_factory(course, EnrollmentStatus.ACTIVE, 3)
    draft = Course.objects.create(title="Draft", slug="draft", organization_id=course.organization_id)

    courses = {item["id"]: item for item in org_admin_client.get(get_url()).context["appContext"]["dashboardCourses"]}

    assert (courses[course.id]["finished"], courses[course.id]["learners"]) == (2, 5)
    assert courses[course.id]["nextStep"] is None
    assert courses[draft.id]["learners"] == 0


def test_next_step_of_a_course_without_learners(org_admin_client, course, course_lesson_content):
    def next_step():
        (item,) = org_admin_client.get(get_url()).context["appContext"]["dashboardCourses"]
        return item["nextStep"]

    assert next_step() == "open"

    type(course).objects.update(enabled=True)
    assert next_step() == "enrollment"

    # Enabled, but there is nothing to send.
    type(course_lesson_content).objects.update(is_published=False)
    assert next_step() == "content"


def test_dashboard_data_leaves_out_other_organizations(superadmin_client, pending_submission, course):
    from django_email_learning.models import Course, Organization

    other = Organization.objects.create(name="Other")
    Course.objects.filter(id=course.id).update(organization=other)

    assert _tasks(superadmin_client) == []
    assert course.id not in [
        item["id"] for item in superadmin_client.get(get_url()).context["appContext"]["dashboardCourses"]
    ]


def test_help_url_defaults_to_the_docs_and_can_be_changed(org_admin_client, settings):
    def help_url():
        return org_admin_client.get(get_url()).context["appContext"]["helpUrl"]

    assert "readthedocs" in help_url()
    settings.DJANGO_EMAIL_LEARNING = {**settings.DJANGO_EMAIL_LEARNING, "HELP_URL": None}
    assert help_url() is None
