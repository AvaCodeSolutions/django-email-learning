from datetime import timedelta
from typing import Any, Dict, List

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _, ngettext

from django_email_learning.models import (
    Course,
    Enrollment,
    Learner,
    Newsletter,
    NewsletterSubscriber,
    Organization,
    OrganizationUser,
)
from django_email_learning.platform.dashboard_data import (
    course_progress,
    ready_course_tasks,
    review_tasks,
    unconfirmed_learner_tasks,
)
from django_email_learning.platform.dashboard_sections import DashboardSection
from django_email_learning.platform.features import PlatformFeature
from django_email_learning.platform.views.base import BasePlatformView

DEFAULT_DASHBOARD_SECTIONS = [
    DashboardSection.NEEDS_ATTENTION,
    DashboardSection.SETUP_PROGRESS,
    DashboardSection.OVERVIEW,
    DashboardSection.COURSES,
    DashboardSection.QUICK_ACTIONS,
    DashboardSection.SPONSOR,
]

CUSTOM_COMPONENT_PREFIX = f"{DashboardSection.CUSTOM_COMPONENT.value}:"


@method_decorator(login_required, name="dispatch")
class Dashboard(BasePlatformView):
    template_name = "platform/dashboard.html"

    def get_dashboard_sections(self) -> List[str]:
        """
        Ordered list of section keys to render below the always-first Welcome
        section. Built-in sections are plain keys ("overview", "quick_actions", …);
        a named custom slot is "custom_component:<name>", resolved against
        get_dashboard_custom_components(). Override DASHBOARD.SECTIONS in settings,
        or override this method, to reorder, drop, or add sections.
        """
        configured = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("DASHBOARD", {}).get("SECTIONS")
        if configured:
            return list(configured)
        return [section.value for section in DEFAULT_DASHBOARD_SECTIONS]

    def get_dashboard_custom_components(self) -> Dict[str, Dict[str, str]]:
        """
        Name -> {componentTag, scriptUrl, styleUrl} for every custom dashboard
        component available to reference from get_dashboard_sections(), using the
        same shape as SIDEBAR.CUSTOM_COMPONENT. Configure via DASHBOARD.CUSTOM_COMPONENTS
        in settings, or override this method.
        """
        return getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("DASHBOARD", {}).get("CUSTOM_COMPONENTS", {})

    @staticmethod
    def get_launch_progress(organization_id: str) -> Dict[str, Any]:
        """
        How far the organization has come in getting a course to its first learner,
        and the course to continue with. A later milestone implies the earlier ones,
        so an organization that has had learners isn't sent back to an earlier step
        when it closes or unpublishes a course.
        """
        courses = Course.objects.filter(organization_id=organization_id).order_by("-id")
        published_courses = courses.filter(coursecontent__track__isnull=True, coursecontent__is_published=True)
        latest_course = courses.first()
        latest_published_course = published_courses.first()
        latest_open_course = courses.filter(enabled=True).first()

        has_enrollment = Enrollment.objects.filter(course__organization_id=organization_id).exists()
        has_open_course = has_enrollment or latest_open_course is not None
        next_course = latest_open_course or latest_published_course or latest_course
        return {
            "hasCourse": latest_course is not None,
            "hasPublishedContent": has_open_course or latest_published_course is not None,
            "hasOpenCourse": has_open_course,
            "hasEnrollment": has_enrollment,
            "nextCourseId": next_course.id if next_course else None,
        }

    @staticmethod
    def get_tasks(organization_id: str, app_context: Dict[str, Any], has_enrollment: bool) -> List[Dict[str, Any]]:
        """What is waiting for this user, limited to what their role lets them act on."""
        tasks: List[Dict[str, Any]] = []
        if app_context["organizationLocked"]:
            return tasks
        role = app_context["userRole"]
        if app_context["isInstructor"]:
            tasks += review_tasks(organization_id)
        if role in ("admin", "instructor"):
            tasks += unconfirmed_learner_tasks(organization_id)
        # Until the first enrollment, the setup steps already point at the course to enable.
        if role != "viewer" and has_enrollment:
            tasks += ready_course_tasks(organization_id)
        return tasks

    def get_context_data(self, **kwargs) -> Dict:  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Dashboard")

        sections = self.get_dashboard_sections()
        referenced_custom_component_names = {
            section[len(CUSTOM_COMPONENT_PREFIX) :]
            for section in sections
            if section.startswith(CUSTOM_COMPONENT_PREFIX)
        }
        available_custom_components = self.get_dashboard_custom_components()
        context["appContext"]["dashboardSections"] = sections
        context["appContext"]["dashboardCustomComponents"] = {
            name: available_custom_components[name]
            for name in referenced_custom_component_names
            if name in available_custom_components
        }

        organization_id = self.get_or_set_active_organization()
        organization = Organization.objects.get(id=organization_id)
        active_org_user = (
            None
            if self.request.user.is_superuser
            else OrganizationUser.objects.filter(  # type: ignore[misc]
                user=self.request.user, organization_id=organization_id
            ).first()
        )
        newsletters_enabled = PlatformFeature.NEWSLETTERS in self.get_available_features()

        newsletter_subscribers = 0
        if newsletters_enabled:
            newsletter_subscribers = NewsletterSubscriber.objects.filter(
                newsletter__organization_id=organization_id,
                confirmed_at__isnull=False,
            ).count()

        context["appContext"]["activeOrganizationName"] = organization.name
        context["appContext"]["greetingName"] = active_org_user.display_name if active_org_user else None
        context["appContext"]["organizationIsPublic"] = organization.is_public
        context["appContext"]["organizationPublicUrl"] = organization.public_url
        context["appContext"]["dashboardSetup"] = {
            **self.get_launch_progress(organization_id),
            "hasTeam": OrganizationUser.objects.filter(organization_id=organization_id).count() > 1,
            "profileComplete": bool(
                organization.description and organization.logo and organization.social_links.exists()
            ),
            "newsletterConfigured": (
                newsletters_enabled and Newsletter.objects.filter(organization_id=organization_id).exists()
            ),
        }
        context["appContext"]["dashboardStats"] = {
            "activeCourses": Course.objects.filter(organization_id=organization_id, enabled=True).count(),
            "enrolledLearners": Learner.objects.filter(organization_id=organization_id).count(),
            "newLearnersThisWeek": Learner.objects.filter(
                organization_id=organization_id, created_at__gte=timezone.now() - timedelta(days=7)
            ).count(),
            "newsletterSubscribers": newsletter_subscribers,
        }
        tasks = (
            self.get_tasks(
                organization_id, context["appContext"], context["appContext"]["dashboardSetup"]["hasEnrollment"]
            )
            if DashboardSection.NEEDS_ATTENTION in sections
            else []
        )
        context["appContext"]["dashboardTasks"] = tasks
        context["appContext"]["dashboardTasksHeading"] = ngettext(
            "%(count)d thing needs you", "%(count)d things need you", len(tasks)
        ) % {"count": len(tasks)}
        context["appContext"]["dashboardCourses"] = (
            course_progress(organization_id) if DashboardSection.COURSES in sections else []
        )
        return context

    def get_locale_messages(self) -> Dict[str, str]:
        return {
            "welcome_back": _("Welcome back"),
            "welcome_back_name": _("Welcome back, NAME"),
            "dashboard_subtitle": _("Here's what's happening at ORGANIZATION_NAME."),
            "setup_checklist_title": _("Finish setting up your organization"),
            "setup_progress": _("DONE of TOTAL done"),
            "welcome_new_name": _("Welcome, NAME. Let's send your first lesson."),
            "welcome_new": _("Welcome. Let's send your first lesson."),
            "welcome_new_description": _(
                "Start with a title and a short description. You can change everything later, and nobody can enroll"
                " until you enable the course."
            ),
            "welcome_new_cta": _("Create your first course"),
            "welcome_new_steps_title": _("Four steps to your first learner"),
            "welcome_new_setup_title": _("When you're ready"),
            "lesson_preview_recipient": _("to your learner, day 1"),
            "lesson_preview_title": _("Lesson 1: your title here"),
            "lesson_preview_body": _(
                "What you write in the lesson editor arrives as an email, on the schedule you set."
            ),
            "task_review_cta": _("Review now"),
            "task_unconfirmed_cta": _("See learners"),
            "task_ready_course_cta": _("Go to course"),
            "courses_title": _("Your courses"),
            "courses_view_all": _("All courses"),
            "course_enabled": _("Enabled"),
            "course_disabled": _("Disabled"),
            "course_finished": _("FINISHED of TOTAL learners finished"),
            "course_no_learners": _("No learners yet"),
            "course_next_content": _("Publish the first lesson"),
            "course_next_open": _("Enable the course"),
            "course_next_enrollment": _("Enroll the first learner"),
            "course_open_cta": _("Open course"),
            "stat_new_learners": _("COUNT new this week"),
            "launch_checklist_title": _("Get your first learner"),
            "setup_course_title": _("Create your first course"),
            "setup_course_description": _("Start with a title and a short description. You can change them later."),
            "setup_course_cta": _("Create course"),
            "setup_content_title": _("Publish your first lesson"),
            "setup_content_description": _("Write a lesson in your course, then switch it to published."),
            "setup_content_cta": _("Add a lesson"),
            "setup_open_title": _("Enable your course"),
            "setup_open_description": _("Learners can only enroll once the course is enabled."),
            "setup_open_cta": _("Go to course"),
            "setup_enrollment_title": _("Enroll your first learner"),
            "setup_enrollment_description": _(
                "Try it with your own email address first, or share the course's public page."
            ),
            "setup_enrollment_cta": _("Go to course"),
            "setup_team_title": _("Invite your team"),
            "setup_team_description": _("Add instructors or co-admins to help manage courses and learners."),
            "setup_team_cta": _("Invite people"),
            "setup_profile_title": _("Complete your organization profile"),
            "setup_profile_description": _("Add a logo and social links so learners recognize you."),
            "setup_profile_cta": _("Edit profile"),
            "organization_profile_public_notice": _("Your organization profile page is public."),
            "organization_profile_public_link_label": _("View public page"),
            "setup_newsletter_title": _("Set up your newsletter"),
            "setup_newsletter_description": _("Send progress updates and announcements to enrolled learners."),
            "setup_newsletter_cta": _("Set up"),
            "overview_title": _("Overview"),
            "stat_active_courses": _("Active courses"),
            "stat_enrolled_learners": _("Enrolled learners"),
            "stat_newsletter_subscribers": _("Newsletter subscribers"),
            "stat_content_delivery_health": _("Content delivery health"),
            "content_delivery_healthy": _("Steady"),
            "content_delivery_warning": _("Needs attention"),
            "content_delivery_critical": _("Not running"),
            "quick_actions_title": _("Quick actions"),
            "action_add_course_title": _("Add a course"),
            "action_add_course_description": _("Start a new course from scratch or duplicate an existing one."),
            "action_add_course_cta": _("Create course"),
            "action_write_newsletter_title": _("Write a newsletter"),
            "action_write_newsletter_description": _("Draft an update to send to your subscribed learners."),
            "action_write_newsletter_cta": _("Open newsletter"),
            "action_view_analytics_title": _("View analytics"),
            "action_view_analytics_description": _("See enrollment and engagement trends across your courses."),
            "action_view_analytics_cta": _("Open analytics"),
            "sponsor_section_title": _("Sponsor"),
            "sponsor_title": _("Enjoying Django Email Learning?"),
            "sponsor_description": _(
                "If this project is useful to you, consider sponsoring its development or leaving a star "
                "on GitHub. Both help a lot."
            ),
            "sponsor_cta": _("Sponsor Django Email Learning"),
            "sponsor_star_cta": _("Star on GitHub"),
            "sponsor_remove_note": _("You can remove this section anytime via DASHBOARD.SECTIONS in your settings."),
            "sponsor_docs_link_label": _("see the docs"),
            "sponsor_dismiss_label": _("Dismiss"),
        }
