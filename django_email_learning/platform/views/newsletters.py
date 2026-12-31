from typing import Dict

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _

from django_email_learning.decorators import is_an_organization_member
from django_email_learning.models import Newsletter
from django_email_learning.platform.views.base import BasePlatformView
from django_email_learning.public.api.views import embeddable_enrollment_enabled


@method_decorator(login_required, name="dispatch")
@method_decorator(is_an_organization_member(), name="dispatch")
class NewsletterDetailView(BasePlatformView):
    template_name = "platform/newsletter.html"

    def get_context_data(self, **kwargs):  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        newsletter = Newsletter.objects.get(
            pk=self.kwargs["newsletter_id"],
            organization_id=self.kwargs["organization_id"],
        )
        context["appContext"]["newsletterId"] = newsletter.id
        context["appContext"]["newsletterTitle"] = newsletter.title
        context["appContext"]["organizationId"] = newsletter.organization_id
        context["appContext"]["embeddableEnrollmentEnabled"] = embeddable_enrollment_enabled()
        context["page_title"] = _("Newsletter: %(title)s") % {"title": newsletter.title}
        return context

    def get_locale_messages(self) -> Dict[str, str]:
        newsletters_settings: dict = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("NEWSLETTERS", {})
        return {
            "scheduled": _("Scheduled"),
            "sent": _("Sent"),
            "blocked": _("Blocked"),
            "skipped": _("Skipped"),
            "sendout_skipped_no_confirmed_subscribers": _(
                "This sendout was skipped because the newsletter had no confirmed subscribers when it was due."
            ),
            "sendout_skipped_default_message": _("This sendout was skipped."),
            "all": _("All"),
            "subject": _("Subject"),
            "scheduled_at": _("Scheduled At"),
            "status": _("Status"),
            "no_sendouts": _("No sendouts yet."),
            "create_sendout": _("Create Sendout"),
            "sendout_subject": _("Subject"),
            "sendout_body": _("Body"),
            "sendout_scheduled_at": _("Scheduled At"),
            "sendout_timezone_helper_text": _("In the organization's timezone, TIMEZONE."),
            "sendout_subject_required": _("Subject is required."),
            "sendout_body_required": _("Body is required."),
            "sendout_scheduled_at_required": _("Scheduled date is required."),
            "sendout_scheduled_at_in_past": _("Scheduled date must be in the future."),
            "sendout_create_error": _("Failed to create sendout. Please try again."),
            "cancel": _("Cancel"),
            "save": _("Save"),
            "actions": _("Actions"),
            "retry_count": _("Retries"),
            "update_sendout": _("Update Sendout"),
            "editing": _("Editing..."),
            "edit_with_ai": _("Edit with AI"),
            "ai_suggestion_label": _("AI suggestion"),
            "ai_suggestion_review_note": _("AI-generated text can be inaccurate — please review it before accepting."),
            "ai_edit_accept": _("Accept"),
            "ai_edit_reject": _("Reject"),
            "ai_edit_error": _("Couldn't edit this text with AI. Please try again."),
            "ai_edit_error_too_long": _("This selection is too long for AI editing. Try selecting a shorter block."),
            "ai_edit_error_too_short": _("This selection is too short for AI editing. Try selecting more text."),
            "upload": _("Upload"),
            "upload_images": _("Upload Images"),
            "no_uploaded_images": _("No uploaded images yet."),
            "uploaded_image_preview": _("Uploaded image preview"),
            "add_image_to_editor": _("Add image to editor"),
            "remove_uploaded_image": _("Remove uploaded image"),
            "confirm_delete_uploaded_image": _("Confirm image deletion"),
            "delete_uploaded_image_warning": _(
                "Please confirm this image is not used anywhere else. Deleting it will break existing links."
            ),
            "uploaded_image_used_in_editor_error": _(
                "This image is already used in the editor content. Remove it from the content before deleting the file."
            ),
            "uploaded_image_delete_failed": _("Failed to delete image file. Please try again."),
            "newsletter_subscribers": _("Subscribers"),
            "sendout_blocked_default_message": newsletters_settings.get("SENDOUT_BLOCKED_MESSAGE")
            or _("This sendout was blocked."),
            "add_to_your_site": _("Add to your site"),
            "embed_customize_form_title": _("Customize your form"),
            "embed_preview_title": _("Preview"),
            "embed_button_bg_color_label": _("Button background"),
            "embed_button_text_color_label": _("Button text color"),
            "embed_code_dialog_title": _("Embed on your site"),
            "embed_code_dialog_description": _(
                "Paste these snippets into your own website's HTML to let visitors subscribe directly from your site."
            ),
            "embed_script_step_title": _("1. Add this once to your site (e.g. in your footer)"),
            "embed_widget_step_title": _("2. Place this wherever you want the subscribe form to appear"),
            "embed_code_loading": _("Loading embed code..."),
            "embed_code_error": _("Couldn't load the embed code. Please try again."),
            "copy_embed_script": _("Copy script"),
            "copy_embed_widget": _("Copy widget tag"),
            "embed_code_copied": _("Copied!"),
            "close": _("Close"),
        }


@method_decorator(login_required, name="dispatch")
@method_decorator(is_an_organization_member(), name="dispatch")
class NewsletterSubscribersView(BasePlatformView):
    template_name = "platform/newsletter_subscribers.html"

    def get_context_data(self, **kwargs):  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        newsletter = Newsletter.objects.get(
            pk=self.kwargs["newsletter_id"],
            organization_id=self.kwargs["organization_id"],
        )
        context["appContext"]["newsletterId"] = newsletter.id
        context["appContext"]["newsletterTitle"] = newsletter.title
        context["appContext"]["organizationId"] = newsletter.organization_id
        context["page_title"] = _("Subscribers: %(title)s") % {"title": newsletter.title}
        return context

    def get_locale_messages(self) -> Dict[str, str]:
        return {
            "subscribers": _("Subscribers"),
            "email": _("Email"),
            "subscribed_at": _("Subscribed At"),
            "no_subscribers": _("No subscribers yet."),
            "delete": _("Delete"),
            "confirm_delete": _("Confirm Delete"),
            "delete_subscriber_warning": _("Are you sure you want to remove this subscriber?"),
            "cancel": _("Cancel"),
            "export_csv": _("Export CSV"),
            "actions": _("Actions"),
            "status": _("Status"),
            "confirmed": _("Confirmed"),
            "pending_confirmation": _("Pending confirmation"),
        }
