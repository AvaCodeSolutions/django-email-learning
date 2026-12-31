import logging
from email.utils import formataddr
from typing import Any, Dict

from django.apps import apps
from django.conf import settings
from django.conf.global_settings import LANGUAGES
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import get_language, get_language_info, gettext as _
from django.views.generic import TemplateView

from django_email_learning.decorators import user_is_platform_admin
from django_email_learning.models import (
    Organization,
    OrganizationUser,
)
from django_email_learning.platform.features import PlatformFeature
from django_email_learning.services import (
    jwt_service,  # noqa: F401 — re-exported for views that import from here
)
from django_email_learning.services.email_sender_service import email_sender_service

DJANGO_EMAIL_LEARNING_SETTINGS: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {})
AI_CONFIGURATIONS: dict = DJANGO_EMAIL_LEARNING_SETTINGS.get("AI", {})
DEFAULT_HELP_URL = "https://django-email-learning.readthedocs.io/en/latest/"
QUIZ_DEFAULTS: dict = DJANGO_EMAIL_LEARNING_SETTINGS.get("QUIZ_DEFAULTS", {})


def _unique(values) -> list:  # type: ignore[no-untyped-def]
    """Return the truthy values, in order, with duplicates removed."""
    seen: set = set()
    result = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


@method_decorator(login_required, name="dispatch")
class BasePlatformView(TemplateView):
    """Base view for all platform views with shared context"""

    def get_context_data(self, **kwargs) -> Dict[str, Any]:  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        context.update(self.get_shared_context())
        return context

    def render_to_response(self, context, **response_kwargs):  # type: ignore[no-untyped-def]
        app_context = context.get("appContext", {})
        # Dashboard's custom components, the organization page's custom tabs and the gate
        # editor's components carry the same scriptUrl/styleUrl as navbarCustomComponents, so
        # their assets are deduped into the same head-injected style/script URL lists rather
        # than duplicating this logic.
        components = (
            list(app_context.get("navbarCustomComponents", []))
            + list(app_context.get("dashboardCustomComponents", {}).values())
            + list(app_context.get("organizationCustomTabs", []))
            + list(app_context.get("gateEditorComponents", []))
        )
        context["navbarComponentStyleUrls"] = _unique(component.get("styleUrl") for component in components)
        context["navbarComponentScriptUrls"] = _unique(component.get("scriptUrl") for component in components)
        return super().render_to_response(context, **response_kwargs)

    def get_shared_context(self) -> Dict[str, Any]:
        """Get shared context for all platform views"""
        active_organization_id = self.get_or_set_active_organization()
        active_organization = Organization.objects.get(id=active_organization_id)
        if self.request.user.is_superuser:
            role = "admin"
            active_org_user = None
        else:
            active_org_user = OrganizationUser.objects.get(  # type: ignore[misc]
                user=self.request.user,
                organization_id=active_organization_id,
            )
            role = active_org_user.role

        # A page can be about another organization than the active one, and it is that
        # organization's status that decides what can be done on the page.
        page_organization_id = self.kwargs.get("organization_id", active_organization_id)
        is_platform_admin = user_is_platform_admin(self.request.user)
        page_organization = Organization.objects.filter(id=page_organization_id).first() or active_organization
        inactive_organization = None if page_organization.is_active else page_organization
        organization_locked = inactive_organization is not None and not is_platform_admin

        current_lang_code = get_language()
        lang_info = get_language_info(current_lang_code)

        domain_wide_conf = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("DOMAIN_WIDE_EMAIL", {})
        domain_wide_domain = domain_wide_conf.get("DOMAIN")
        organization_from_email_preview = (
            formataddr((active_organization.name, f"{active_organization.email_local_part}@{domain_wide_domain}"))
            if domain_wide_domain
            else ""
        )

        return {
            "appContext": {
                "apiBaseUrl": reverse("django_email_learning:api_platform:root")[:-1],
                "platformBaseUrl": reverse("django_email_learning:platform:root")[:-1],
                "analyticsBaseUrl": {
                    "base": (
                        reverse(
                            "django_email_learning:api_analytics:enrollments_over_time",
                            kwargs={"organization_id": active_organization_id},
                        ).rsplit("/enrollments", 1)[0]
                    ),
                    "orgId": active_organization_id,
                },
                "sidebarCustomComponent": {
                    "scriptUrl": DJANGO_EMAIL_LEARNING_SETTINGS.get("SIDEBAR", {})
                    .get("CUSTOM_COMPONENT", {})
                    .get("SCRIPT_URL"),
                    "componentTag": DJANGO_EMAIL_LEARNING_SETTINGS.get("SIDEBAR", {})
                    .get("CUSTOM_COMPONENT", {})
                    .get("COMPONENT_TAG"),
                    "styleUrl": DJANGO_EMAIL_LEARNING_SETTINGS.get("SIDEBAR", {})
                    .get("CUSTOM_COMPONENT", {})
                    .get("STYLE_URL"),
                },
                "navbarCustomComponents": [],
                # The pages show a viewer everything read-only, which is all that anyone
                # may do in a locked organization.
                "userRole": "viewer" if organization_locked else role,
                "organizationLocked": organization_locked,
                "inactiveOrganizationUrl": getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get(
                    "INACTIVE_ORGANIZATION_URL"
                ),
                "canChangeOrganizationStatus": is_platform_admin,
                "organizationTimezone": page_organization.effective_timezone,
                # Buttons in the content editor are drawn in it, as they will be in the email.
                "brandColor": active_organization.brand_color,
                "currentUserId": self.request.user.id if self.request.user.is_authenticated else None,
                "direction": "rtl" if lang_info["bidi"] else "ltr",
                "isPlatformAdmin": (
                    self.request.user.is_superuser
                    or (
                        self.request.user.is_authenticated
                        and getattr(self.request.user, "has_platform_admin_role", False)
                    )
                ),
                "isInstructor": (
                    self.request.user.is_superuser
                    or (active_org_user is not None and active_org_user.can_act_as_instructor())
                ),
                "aiTextEditingModel": AI_CONFIGURATIONS.get("TEXT_EDITING_MODEL"),
                "availableFeatures": [f.value for f in self.get_available_features()],
                "customLogo": {
                    "horizontalLight": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {})
                    .get("HORIZONTAL_LOCKUP", {})
                    .get("LIGHT_BACKGROUND"),
                    "horizontalDark": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {})
                    .get("HORIZONTAL_LOCKUP", {})
                    .get("DARK_BACKGROUND"),
                    "verticalLight": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {})
                    .get("VERTICAL_LOCKUP", {})
                    .get("LIGHT_BACKGROUND"),
                    "verticalDark": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {})
                    .get("VERTICAL_LOCKUP", {})
                    .get("DARK_BACKGROUND"),
                    "markLight": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {}).get("MARK", {}).get("LIGHT_BACKGROUND"),
                    "markDark": DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO", {}).get("MARK", {}).get("DARK_BACKGROUND"),
                }
                if DJANGO_EMAIL_LEARNING_SETTINGS.get("LOGO")
                else None,
                "isOrganizationAdmin": (
                    self.request.user.is_superuser
                    or (
                        OrganizationUser.objects.filter(
                            user=self.request.user,
                            organization_id=active_organization_id,
                            role="admin",
                        ).exists()  # type: ignore[misc]
                    )
                ),
                "organizationIsPublic": active_organization.is_public,
                "helpUrl": getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("HELP_URL", DEFAULT_HELP_URL),
                "activeOrganizationBrandColor": active_organization.brand_color,
                "platformFromEmail": email_sender_service.from_email,
                "organizationFromEmailPreview": organization_from_email_preview,
                "domainWideEmailEnabled": bool(domain_wide_conf.get("ENABLED") and domain_wide_domain),
                "localeMessages": {
                    "dashboard": _("Dashboard"),
                    "organizations": _("Organizations"),
                    "course_management": _("Course Management"),
                    "learners": _("Learners"),
                    "analytics": _("Analytics"),
                    "settings": _("Settings"),
                    "help_and_guides": _("Help and guides"),
                    "api_keys": _("API Keys"),
                    "content_delivery_job": _("Content Delivery Job"),
                    "last_run": _("Last Run:"),
                    "organization_inactive_message": _(
                        "%(name)s is inactive. You can view its data, but not change it."
                    )
                    % {"name": inactive_organization.name if inactive_organization else ""},
                    "organization_inactive_link": _("Learn more"),
                    "never_run": _("This job has never been executed."),
                    "content_delivery_tooltip": _(
                        "This job should run on a regular schedule to ensure timely content delivery."
                        " Configure a cron job or cloud scheduler to execute it at appropriate intervals,"
                        " such as every five minutes."
                    ),
                }
                | self.get_locale_messages(),
                "languageOptions": [{"value": code, "label": name} for code, name in LANGUAGES],
            },
            "activeOrganizationId": active_organization_id,
            "favicon": DJANGO_EMAIL_LEARNING_SETTINGS.get("FAVICON"),
        }

    def get_available_features(self) -> set[PlatformFeature]:
        features: set[PlatformFeature] = {
            PlatformFeature.CREATE_COURSE,
            PlatformFeature.CAN_ADD_MEMBER,
            PlatformFeature.ORGANIZATION_API,
        }
        if AI_CONFIGURATIONS.get("TEXT_EDITING_MODEL"):
            features.add(PlatformFeature.AI_EDIT)
        if DJANGO_EMAIL_LEARNING_SETTINGS.get("GOOGLE_OAUTH", {}).get("CLIENT_ID") and apps.is_installed(
            "django_email_learning.oauth_integrations"
        ):
            features.add(PlatformFeature.GOOGLE_WORKSPACE_ENROLL)
        if getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("NEWSLETTERS"):
            features.add(PlatformFeature.NEWSLETTERS)
            features.add(PlatformFeature.CREATE_NEWSLETTER)
        return features

    def get_locale_messages(self) -> Dict[str, str]:
        return {}

    def _can_use_organization(self, organization_id: Any) -> bool:
        """Whether the user may currently work in the organization with this id.

        Superusers aren't members of anything, so for them any existing organization
        counts; everyone else needs a live membership, which — being a foreign key —
        also proves the organization itself still exists.
        """
        try:
            if self.request.user.is_superuser:
                return Organization.objects.filter(id=organization_id).exists()
            return OrganizationUser.objects.filter(  # type: ignore[misc]
                user=self.request.user,
                organization_id=organization_id,
            ).exists()
        except (TypeError, ValueError):
            # Session contents outlive the code that wrote them, so the stored id isn't
            # guaranteed to be something the primary key can even be compared against.
            return False

    def get_or_set_active_organization(self) -> str:
        org = self.request.session.get("active_organization_id")
        if org and self._can_use_organization(org):
            return org
        if org:
            # The session value is a hint, not a fact: the organization it names can be
            # deleted, or the user's membership in it revoked, long after it was written
            # (and UpdateSessionView lets a superuser point the session at any id at all).
            # Trusting it blindly meant Organization.objects.get() in get_shared_context
            # raised DoesNotExist on every platform page for the rest of that session, with
            # no way back short of clearing cookies, so drop it and resolve again below.
            logging.info("Discarding stale active_organization_id %r from session", org)
            del self.request.session["active_organization_id"]
            org = None

        memberships = self.request.user.memberships  # type: ignore[union-attr]
        member = memberships.filter(organization__status=Organization.Status.ACTIVE).first() or memberships.first()
        logging.debug(f"User memberships: {member}")
        if member:
            org = member.organization
        elif self.request.user.is_superuser:
            org = Organization.objects.first()

        if org:
            logging.debug(f"Active organization: {org}")
            self.request.session["active_organization_id"] = str(org.id)
            return str(org.id)

        raise Exception("No active organization found for the user.")
