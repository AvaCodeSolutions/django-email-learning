import json

from django.conf import settings
from django.db.models import Prefetch
from django.http import Http404, HttpRequest, HttpResponse, HttpResponsePermanentRedirect
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import get_language, get_language_info, gettext as _, ngettext
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import TemplateView

from django_email_learning.models import Course, Newsletter, Organization
from django_email_learning.public.serializers import (
    OrganizationSerializer,
    PublicCourseSerializer,
    PublicInstructorSerializer,
    SocialLinkSerializer,
)
from django_email_learning.services import content_sequence_service
from django_email_learning.services.newsletter_subscription_service import default_max_subscribers

# Same substitution Django's json_script template filter uses: these characters
# are meaningless to a JSON parser (valid unicode escapes) but meaningful to an
# HTML parser, which scans <script> contents for a literal "</script>" byte
# sequence regardless of JSON string quoting. Without this, a description
# containing "</script><script>...</script>" would prematurely close the
# JSON-LD script block and open a new, executable one.
_JSON_LD_SCRIPT_ESCAPES = {
    ord(">"): "\\u003E",
    ord("<"): "\\u003C",
    ord("&"): "\\u0026",
}


def _dumps_for_script_tag(data: object) -> str:
    return json.dumps(data).translate(_JSON_LD_SCRIPT_ESCAPES)


def get_terms_of_service_url() -> str | None:
    return settings.DJANGO_EMAIL_LEARNING.get("TERMS_OF_SERVICE_URL")  # type: ignore[return-value]


def get_favicon_links(organization: Organization) -> list[dict[str, str]]:
    """The <link rel="icon"> tags for an organization's public pages, best first:
    the PNG rendered from its logo, else the logo itself (a vector logo, or one
    whose PNG has not been rendered yet), else the platform's vertical lockup.
    Both lockups are offered with a colour-scheme media query so the browser
    picks the one drawn for its tab background. An empty list leaves the
    library's own favicon in place.
    """
    if organization.favicon:
        return [{"href": organization.favicon.url, "type": "image/png"}]
    if organization.logo:
        return [{"href": organization.logo.url}]

    vertical = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("LOGO", {}).get("VERTICAL_LOCKUP", {})
    light, dark = vertical.get("LIGHT_BACKGROUND"), vertical.get("DARK_BACKGROUND")
    if light and dark:
        return [
            {"href": light, "media": "(prefers-color-scheme: light)"},
            {"href": dark, "media": "(prefers-color-scheme: dark)"},
        ]
    if light or dark:
        return [{"href": light or dark}]
    return []


def canonical_redirect(request: HttpRequest, canonical_path: str) -> HttpResponsePermanentRedirect | None:
    """A permanent redirect to ``canonical_path`` - keeping the query string, so
    campaign parameters survive - when the page was reached at any other address:
    an id-based one from before organizations had slugs, or the library's own
    route when the host serves the page elsewhere (PUBLIC_URL_NAMES).
    """
    if request.path == canonical_path:
        return None
    query = request.META.get("QUERY_STRING", "")
    return HttpResponsePermanentRedirect(f"{canonical_path}?{query}" if query else canonical_path)


def get_organization_json_ld_links(organization: Organization) -> dict[str, object]:
    json_ld_links: dict[str, object] = {"url": organization.public_url}
    same_as = [link.url for link in organization.social_links.all()]

    if same_as:
        json_ld_links["sameAs"] = same_as

    return json_ld_links


def build_organization_courses_json_ld(courses: list[PublicCourseSerializer], organization: Organization) -> str:
    course_list = []
    for course in courses:
        course_data: dict[str, object] = {
            "@type": "Course",
            "name": course.title,
            "description": course.description,
            "inLanguage": course.language,
        }
        course_data["provider"] = {"@type": "Organization", "name": organization.name}

        course_data["provider"].update(get_organization_json_ld_links(organization))  # type: ignore[attr-defined]
        if course.image:
            course_data["image"] = course.image
        course_list.append(course_data)
    return _dumps_for_script_tag(
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "itemListElement": course_list,
        }
    )


def build_single_course_json_ld(  # type: ignore[no-untyped-def]
    course: Course,
    course_data: PublicCourseSerializer,
    request,
) -> str:
    course_json_ld: dict[str, object] = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": course.title,
        "description": course.description,
        "url": request.build_absolute_uri(),
        "inLanguage": course.language,
        "provider": {
            "@type": "Organization",
            "name": course.organization.name,
        },
    }

    course_json_ld["provider"].update(  # type: ignore[attr-defined]
        get_organization_json_ld_links(course.organization)
    )

    if course_data.image:
        course_json_ld["image"] = course_data.image

    if course.organization.logo:
        course_json_ld["provider"]["logo"] = request.build_absolute_uri(  # type: ignore[index]
            course.organization.logo.url
        )

    if course.organization.description:
        course_json_ld["provider"]["description"] = course.organization.description  # type: ignore[index]

    if course.target_audience:
        course_json_ld["audience"] = {
            "@type": "Audience",
            "audienceType": course.target_audience,
        }

    if course.price is not None:
        course_json_ld["offers"] = {
            "@type": "Offer",
            "price": f"{course.price:.2f}",
            "priceCurrency": course.price_currency,
            "category": "Free" if course.price == 0 else "Paid",
        }

    if course_data.lessons:
        course_json_ld["teaches"] = course_data.lessons

    return _dumps_for_script_tag(course_json_ld)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class OrganizationView(TemplateView):
    template_name = "public/organization.html"
    organization: Organization

    def get_max_subscribers(self) -> int:
        return default_max_subscribers()

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        # Reached by slug, or by id at the address the page had before slugs.
        # Only a public organization's page redirects, so the redirect never
        # gives away the name of a private one.
        if "organization_slug" in kwargs:
            lookup = {"slug": kwargs["organization_slug"]}
        else:
            lookup = {"id": kwargs.get("organization_id")}
        organization = Organization.objects.filter(
            is_public=True, status=Organization.Status.PUBLISHED, **lookup
        ).first()
        if organization is None:
            raise Http404(_("Organization does not exist"))
        self.organization = organization
        redirect = canonical_redirect(request, organization.get_public_path())
        if redirect:
            return redirect
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs) -> dict:  # type: ignore[no-untyped-def]
        get_token(self.request)  # Ensure CSRF token is set in cookies
        organization_id: int = self.organization.id
        context = super().get_context_data(**kwargs)
        # Add any additional context if needed
        organization_details = Organization.objects.filter(
            id=organization_id,
            is_public=True,
            status=Organization.Status.PUBLISHED,
        ).prefetch_related(
            Prefetch(
                "course_set",
                queryset=Course.objects.filter(enabled=True, is_public=True).select_related("imap_connection"),
                to_attr="courses",
            ),
            "social_links",
        )
        if organization_details.exists():
            organization = organization_details.first()
            if not organization:
                raise Http404(_("Organization does not exist"))
            max_subscribers = self.get_max_subscribers()
            open_newsletters = {
                n.id: n
                for n in Newsletter.objects.filter(organization_id=organization_id)
                if n.subscribers.count() < max_subscribers
            }
            courses = []
            for course in organization.courses:
                course_newsletter = open_newsletters.get(course.newsletter_id) if course.newsletter_id else None
                course_lang_info = get_language_info(course.language)
                course_data = PublicCourseSerializer(
                    id=course.id,
                    title=course.title,
                    slug=course.slug,
                    description=course.description,
                    image=self.request.build_absolute_uri(course.image.url) if course.image else None,
                    imap_email=course.imap_connection.email if course.imap_connection else None,
                    language=course.language,
                    is_rtl=course_lang_info["bidi"],
                    newsletter_id=course_newsletter.id if course_newsletter else None,
                    newsletter_title=course_newsletter.title if course_newsletter else None,
                    is_enrollment_gated=course.is_enrollment_gated,
                )
                courses.append(course_data)
            organization_data = OrganizationSerializer(
                id=organization.id,
                name=organization.name,
                logo_url=organization.logo.url if organization.logo else None,
                description=organization.description,
                courses=courses,
                public_url=organization.public_url,
                social_links=[
                    SocialLinkSerializer(platform=link.platform, url=link.url)
                    for link in organization.social_links.all()
                ],
                brand_color=organization.brand_color,
            )
            enroll_api_path = reverse("django_email_learning:api_public:enroll")
            subscribe_api_path = reverse(
                "django_email_learning:api_public:newsletter_subscribe",
                kwargs={"organization_id": organization_id},
            )
            current_lang_code = get_language()
            lang_info = get_language_info(current_lang_code)
            context["appContext"] = {
                "organization": organization_data.model_dump(),
                "enrollApiUrl": f"{settings.DJANGO_EMAIL_LEARNING['SITE_BASE_URL']}{enroll_api_path}",
                "newsletterSubscribeApiUrl": f"{settings.DJANGO_EMAIL_LEARNING['SITE_BASE_URL']}{subscribe_api_path}",
                "enrollmentOpen": organization.can_enroll_learner(),
                "newsletters": [{"id": n.id, "title": n.title} for n in open_newsletters.values()],
                "direction": "rtl" if lang_info["bidi"] else "ltr",
                "termsOfServiceUrl": get_terms_of_service_url(),
                "localeMessages": {
                    "courses": _("Courses"),
                    "enroll_now": _("Enroll Now"),
                    "enrolled": _("Enrolled"),
                    "enrol_for_course": _("Enroll for COURSE_NAME"),
                    "email": _("email"),
                    "cancel": _("Cancel"),
                    "submit": _("Submit"),
                    "enrollment_success": _(
                        "We've sent a confirmation email to verify your enrollment."
                        " Please check your inbox and follow the link to complete the process."
                        " Don't see it? Check your Spam or Junk folder."
                    ),
                    "enrollment_gated_success": _(
                        "Thanks for enrolling! We've emailed you the next steps to complete your enrollment."
                        " Don't see it? Check your Spam or Junk folder."
                    ),
                    "enrollment_failed": _("Enrollment failed. Please try again."),
                    "no_courses_available": _("No courses available."),
                    "email_required": _("Email is required"),
                    "email_invalid": _("Please enter a valid email address"),
                    "course_language": _("Course language"),
                    "in_app_browser_or_disabled_cookies": _(
                        "It seems you are using an in-app browser or have disabled cookies."
                        " Please open this link in a regular browser and ensure cookies are enabled"
                        " to enroll in courses."
                    ),
                    "continue": _("Continue"),
                    "linkedin_page": _("LinkedIn"),
                    "youtube_channel": _("YouTube"),
                    "website": _("Website"),
                    "facebook_page": _("Facebook"),
                    "instagram": _("Instagram"),
                    "tiktok": _("TikTok"),
                    "twitter_x": _("X (Twitter)"),
                    "whatsapp_channel": _("WhatsApp"),
                    "telegram_channel": _("Telegram"),
                    "substack": _("Substack"),
                    "terms_of_service_confirmation": _(
                        "By enrolling, you agree to our"
                        " <a href='TERMS_OF_SERVICE_URL' target='_blank'>Terms of Service</a>."
                    ),
                    "newsletters": _("Newsletters"),
                    "newsletter_subscribe_intro": _("Choose which updates you'd like to receive by email:"),
                    "newsletter_subscribe": _("Subscribe"),
                    "newsletter_subscribe_success": _("Almost there! Check your email to confirm your subscription."),
                    "newsletter_subscribe_error": _("Subscription failed. Please try again."),
                    "newsletter_select_one": _("Please select at least one newsletter."),
                    "subscribe_to_newsletter": _("Subscribe to NEWSLETTER_TITLE"),
                },
            }
            context["organization_name"] = organization.name
            context["organization_description"] = organization.description
            context["organization_logo_url"] = (
                self.request.build_absolute_uri(organization.logo.url) if organization.logo else None
            )

            if len(courses) > 0:
                context["json_ld"] = build_organization_courses_json_ld(courses, organization)
            context["page_title"] = organization.name
            context["favicon_links"] = get_favicon_links(organization)
            return context

        # If organization not found, raise 404
        raise Http404(_("Organization does not exist"))


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CourseView(TemplateView):
    template_name = "public/course.html"
    course: Course

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:  # type: ignore[no-untyped-def]
        # Reached by organization slug, or by organization id at the address the
        # page had before slugs. Only a public course redirects, so the redirect
        # never gives away the name of a private organization.
        if "organization_slug" in kwargs:
            organization_lookup = {"organization__slug": kwargs["organization_slug"]}
        else:
            organization_lookup = {"organization__id": kwargs.get("organization_id")}
        try:
            self.course = (
                Course.objects.select_related("organization")
                .prefetch_related("organization__social_links", "instructors__org_user__user")
                .get(
                    slug=kwargs.get("course_slug"),
                    enabled=True,
                    is_public=True,
                    organization__is_public=True,
                    organization__status=Organization.Status.PUBLISHED,
                    **organization_lookup,
                )
            )
        except Course.DoesNotExist:
            raise Http404(_("Course does not exist"))
        redirect = canonical_redirect(request, self.course.get_public_path())
        if redirect:
            return redirect
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs) -> dict:  # type: ignore[no-untyped-def]
        get_token(self.request)  # Ensure CSRF token is set in cookies
        context = super().get_context_data(**kwargs)
        course = self.course

        course_lang_info = get_language_info(course.language)
        lesson_contents = list(
            course.coursecontent_set.filter(lesson__isnull=False, is_published=True)
            .select_related("lesson")
            .order_by("priority")
        )
        gates = content_sequence_service.gates_ahead(course)
        # A CourseInstructor always references an org_user that can act as an
        # instructor, which requires a display_name - but guard anyway rather
        # than ever fall back to exposing the user's email on a public page.
        instructors = [
            PublicInstructorSerializer(
                name=instructor.org_user.display_name,
                avatar=self.request.build_absolute_uri(instructor.org_user.photo.url)
                if instructor.org_user.photo
                else None,
            )
            for instructor in course.instructors.all()
            if instructor.org_user.display_name
        ]
        course_data = PublicCourseSerializer(
            id=course.id,
            title=course.title,
            slug=course.slug,
            description=course.description,
            image=self.request.build_absolute_uri(course.image.url) if course.image else None,
            imap_email=None,
            language=course.language,
            is_rtl=course_lang_info["bidi"],
            target_audience=course.target_audience,
            price=f"{course.price:.2f}" if course.price is not None else None,
            price_currency=course.price_currency,
            price_subtitle=course.price_subtitle,
            instructors=instructors,
            external_references=[{"name": ref.name, "url": ref.url} for ref in course.external_references.all()]
            or None,
            lessons=[content.lesson.title for content in lesson_contents],  # type: ignore[union-attr]
            lesson_gates=[gate.title if (gate := gates.get(content.id)) else None for content in lesson_contents],
            is_enrollment_gated=course.is_enrollment_gated,
        )
        organization_data = OrganizationSerializer(
            id=course.organization.id,
            name=course.organization.name,
            logo_url=self.request.build_absolute_uri(course.organization.logo.url)
            if course.organization.logo
            else None,
            description=course.organization.description,
            public_url=course.organization.public_url,
            social_links=[
                SocialLinkSerializer(platform=link.platform, url=link.url)
                for link in course.organization.social_links.all()
            ],
            brand_color=course.organization.brand_color,
        )
        enroll_api_path = reverse("django_email_learning:api_public:enroll")
        current_lang_code = get_language()
        lang_info = get_language_info(current_lang_code)
        context["appContext"] = {
            "course": course_data.model_dump(),
            "organization": organization_data.model_dump(),
            "enrollApiUrl": f"{settings.DJANGO_EMAIL_LEARNING['SITE_BASE_URL']}{enroll_api_path}",
            "enrollmentOpen": course.organization.can_enroll_learner(),
            "direction": "rtl" if lang_info["bidi"] else "ltr",
            "courseLanguageName": course_lang_info["name_local"],
            "shareUrl": course.public_url,
            "termsOfServiceUrl": get_terms_of_service_url(),
            "localeMessages": {
                "enroll_now": _("Enroll Now"),
                "enrol_for_course": _("Enroll for COURSE_NAME"),
                "email": _("email"),
                "cancel": _("Cancel"),
                "submit": _("Submit"),
                "enrollment_success": _(
                    "We've sent a confirmation email to verify your enrollment."
                    " Please check your inbox and follow the link to complete the process."
                    " Don't see it? Check your Spam or Junk folder."
                ),
                "enrollment_gated_success": _(
                    "Thanks for enrolling! We've emailed you the next steps to complete your enrollment."
                    " Don't see it? Check your Spam or Junk folder."
                ),
                "enrollment_failed": _("Enrollment failed. Please try again."),
                "email_required": _("Email is required"),
                "email_invalid": _("Please enter a valid email address"),
                "course_language": _("Course language"),
                "topics_covered": _("Here is the list of topics covered in this course:"),
                "locked": _("Locked"),
                "unlocks_after": _("Unlocks after GATE_TITLE"),
                "provided_by": _("Provided by ORGANIZATION_NAME"),
                "in_app_browser_or_disabled_cookies": _(
                    "It seems you are using an in-app browser or have disabled cookies."
                    " Please open this link in a regular browser and ensure cookies are enabled"
                    " to enroll in courses."
                ),
                "continue": _("Continue"),
                "target_audience_title": _("Who is this course for?"),
                "external_references_title": _("External References"),
                "instructors_title": _("Instructors"),
                "delivered_by_email": _("Delivered by email"),
                "share_course": _("Share this course"),
                "share_after_enrollment": _("Know someone who would enjoy this course? Share it with them."),
                # Translators: PLATFORM is a social network name, such as LinkedIn.
                "share_on": _("Share on PLATFORM"),
                "share_by_email": _("Share by email"),
                "copy_link": _("Copy link"),
                "link_copied": _("Link copied"),
                "more_share_options": _("More sharing options"),
                "lesson_count": ngettext("%(count)d lesson", "%(count)d lessons", len(course_data.lessons))
                % {"count": len(course_data.lessons)},
                "terms_of_service_confirmation": _(
                    "By enrolling, you agree to our"
                    " <a href='TERMS_OF_SERVICE_URL' target='_blank'>Terms of Service</a>."
                ),
            },
        }
        context["course_title"] = course.title
        context["course_url"] = course.public_url
        context["course_description"] = course.description
        context["course_image_url"] = self.request.build_absolute_uri(course.image.url) if course.image else None
        context["json_ld"] = build_single_course_json_ld(
            course=course,
            course_data=course_data,
            request=self.request,
        )
        context["organization_name"] = course.organization.name
        context["organization_description"] = course.organization.description
        context["organization_logo_url"] = (
            self.request.build_absolute_uri(course.organization.logo.url) if course.organization.logo else None
        )
        context["page_title"] = course.title
        context["favicon_links"] = get_favicon_links(course.organization)
        return context
