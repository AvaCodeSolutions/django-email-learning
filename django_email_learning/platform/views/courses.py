from typing import Any, Dict, List, Optional

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.utils.translation import get_language_info, gettext as _

from django_email_learning.decorators import is_an_organization_member
from django_email_learning.models import (
    Course,
    Newsletter,
)
from django_email_learning.platform.views.base import (
    QUIZ_DEFAULTS,
    BasePlatformView,
)
from django_email_learning.public.api.views import embeddable_enrollment_enabled


@method_decorator(login_required, name="dispatch")
class Courses(BasePlatformView):
    template_name = "platform/courses.html"

    def get_context_data(self, **kwargs) -> dict:  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Courses")
        return context

    def get_locale_messages(self) -> Dict[str, str]:
        return {
            "actions": _("Actions"),
            "all": _("All"),
            "enable_course": _("Enable COURSE_NAME"),
            "disable_course": _("Disable COURSE_NAME"),
            "delete_course": _("Delete COURSE_NAME"),
            "enabled": _("Enabled"),
            "disabled": _("Disabled"),
            "title": _("Title"),
            "slug": _("Slug"),
            "filter": _("Filter"),
            "add_course": _("Add a Course"),
            "course_status": _("Course Status"),
            "cancel": _("Cancel"),
            "delete": _("Delete"),
            "create": _("Create"),
            "continue": _("Continue"),
            "update": _("Update"),
            "course_title": _("Course Title"),
            "course_description": _("Course Description"),
            "target_audience": _("Target Audience"),
            "course_price_section": _("Price"),
            "course_price_section_helper_text": _(
                "Optional. Shown above the enroll button on the public course page. Leave the price empty"
                " to show none. Only the price is shown; taking payments is up to you, for example"
                " behind an enrollment or content gate."
            ),
            "course_price": _("Price"),
            "course_price_currency": _("Currency"),
            "course_price_subtitle": _("Price subtitle"),
            "course_price_subtitle_helper_text": _(
                "Optional helper text shown under the price, so learners understand how the price applies:"
                ' for example "Paid from the first lesson", "First 3 lessons free, then paid",'
                ' or "One-time payment".'
            ),
            "course_price_invalid": _("Enter an amount of 0 or more, with at most two digits after the decimal point."),
            "course_price_currency_required": _("Choose the currency of the price."),
            "course_price_requires_amount": _("Enter a price to show a subtitle."),
            "course_is_public": _("Public Course"),
            "course_is_public_helper_text": _(
                "Public courses are visible on your organization's public pages."
                " Turn this off to keep the course private."
            ),
            "course_is_public_disabled_helper_text": _(
                "Courses can't be made public because your organization itself isn't public."
                " Make your organization public first to enable this option."
            ),
            "course_send_certificate": _("Send Certificate on Completion"),
            "course_send_certificate_helper_text": _(
                "When enabled, learners will receive a certificate email upon completing this course."
            ),
            "certificate_fields": _("Certificate Fields"),
            "add_certificate_field": _("Add Field"),
            "certificate_fields_helper_text": _(
                "Add up to 4 optional label/value pairs printed on the certificate, for example"
                ' "CPD Points" / "5", "Level" / "Advanced", or "Study Hours" / "8". Each certificate keeps'
                " the values as they were when it was issued, so later edits don't change certificates"
                " already awarded."
            ),
            "certificate_field_label": _("Label"),
            "certificate_field_value": _("Value"),
            "certificate_field_label_required_helper_text": _(
                "A label is required when a certificate field value is provided."
            ),
            "certificate_field_value_required_helper_text": _(
                "A value is required when a certificate field label is provided."
            ),
            "course_show_organization_footer": _("Show organization branding in email footer"),
            "course_show_organization_footer_helper_text": _(
                "Add your organization's name and social links to the footer of this course's emails."
            ),
            "course_from_email": _("Send course emails from"),
            "course_from_email_platform_option": _("Platform default"),
            "course_from_email_organization_option": _("Organization address"),
            "course_from_email_platform_helper": _("Course emails are sent from ADDRESS."),
            "course_from_email_organization_helper": _("Course emails are sent from ADDRESS."),
            "course_from_email_organization_disabled_helper": _(
                "Sending from your organization's own address requires this installation"
                " to enable a domain-wide sending domain first."
            ),
            "course_from_email_organization_amp_note": _(
                "If this course sends AMP (dynamic) emails, Gmail only renders them for domains registered with Google."
            ),
            "course_from_email_organization_amp_note_link": _("Register for Gmail dynamic email"),
            "external_references": _("External References"),
            "add_external_reference": _("Add Reference"),
            "external_references_helper_text": _(
                "Add up to 10 optional links, such as docs, repos, or supporting resources. These are shown to"
                " learners on the course's public page before they enroll."
            ),
            "reference_name": _("Reference Name"),
            "reference_url": _("Reference URL"),
            "remove": _("Remove"),
            "course_slug": _("Course Slug"),
            "course_language": _("Course Language"),
            "slug_tooltip": _(
                "The slug is a unique identifier for the course used in URLs and API endpoints."
                " It should be lowercase, contain no spaces (use hyphens instead), and be unique"
                " across all courses for your organization. Once set, the slug cannot be changed."
            ),
            "slug_no_space": _("Slug cannot contain spaces. Use hyphens instead."),
            "add_newsletter": _("Link Newsletter"),
            "newsletter_tooltip": _(
                "Link this course to a newsletter. Subscribers of the linked newsletter can be automatically"
                " enrolled when the auto-enroll feature is enabled."
            ),
            "new_newsletter": _("New Newsletter"),
            "newsletter": _("Newsletter"),
            "newsletter_title": _("Title"),
            "newsletter_language": _("Language"),
            "newsletter_create_error": _("Failed to create newsletter. Please try again."),
            "add_imap_connection": _("Add IMAP Connection"),
            "imap_connection_tooltip": _(
                "You don't need an IMAP connection to build your course, but you will need one if you want"
                " your users to interact via email. For example, they can enroll, verify their enrollmnent"
                " or drop out just by sending a message. This is a great solution if your audience has"
                " limited platform access."
            ),
            "new_imap_connection": _("New IMAP Connection"),
            "imap_connection": _("IMAP Connection"),
            "add": _("Add"),
            "email": _("Email"),
            "password": _("Password"),
            "server": _("Server"),
            "port": _("Port"),
            "private": _("Private"),
            "course_enable_confirmation": _("Are you sure you want to enable the course COURSE_NAME?"),
            "course_disable_confirmation": _("Are you sure you want to disable the course COURSE_NAME?"),
            "course_delete_confirmation": _("Are you sure you want to delete the course COURSE_NAME?"),
            "title_required_helper_text": _("The course title is required."),
            "description_required_helper_text": _("The course description is required."),
            "description_max_length_helper_text": _("The course description must be 1000 characters or fewer."),
            "description_char_limit_helper_text": _("COUNT/1000 characters used."),
            "reference_name_required_helper_text": _("A reference name is required when a reference link is provided."),
            "reference_url_required_helper_text": _(
                "A valid reference URL is required when a reference name is provided."
            ),
            "slug_required_helper_text": _("The course slug is required."),
            "language_required_helper_text": _("The course language is required."),
            "email_required_helper_text": _("The email is required."),
            "password_required_helper_text": _("The password is required."),
            "server_required_helper_text": _("The server is required."),
            "port_required_helper_text": _("The port is required."),
            "invalid_port_helper_text": _("The port must be a valid number."),
            "invalid_email_helper_text": _("The email must be a valid email address."),
            "total_enrollments": _("Total Enrollments"),
            "upload_button_label": _("Upload Image"),
            "remove_image": _("Remove Image"),
            "uploaded_image_alt": _("Course Image"),
            "add_folder_helper_text": _(
                "Add folders to fetch emails from. The 'inbox' folder is required and will always be included."
            ),  # noqa: E501
            "add_instructors": _("Add Instructors"),
            "instructors_tooltip": _(
                "Assign instructors from your organization to this course."
                " Instructors can review and approve learner assignment submissions."
            ),
            "select_instructors": _("Select Instructors"),
            "new_instructor": _("New Instructor"),
            "instructor_email": _("Instructor Email"),
            "instructor_display_name": _("Display Name"),
            "instructor_display_name_required": _("Display name is required for instructors."),
            "instructor_photo": _("Instructor Photo"),
            "add_instructor": _("Add Instructor"),
            "instructor_add_failed": _("Failed to add instructor. Please try again."),
            "none": _("None"),
            "imap_connection_failed": _("Failed to create IMAP connection. Please try again."),
            "folder_name_cannot_be_empty": _("Folder name cannot be empty."),
            "folder_already_added": _("Folder already added."),
            "add_folder": _("Add folder"),
            "inbox_required_helper_text": _("'inbox' is required and cannot be removed."),
            "server_error": _("Server error occurred. Please try again later."),
        }


def _resolve_course_organization_id(request, view_kwargs):  # type: ignore[no-untyped-def]
    return Course.objects.filter(pk=view_kwargs["course_id"]).values_list("organization_id", flat=True).first()


@method_decorator(login_required, name="dispatch")
@method_decorator(is_an_organization_member(resolve_org_id=_resolve_course_organization_id), name="dispatch")
class CourseView(BasePlatformView):
    template_name = "platform/course.html"

    def get_context_data(self, **kwargs) -> dict:  # type: ignore[no-untyped-def]
        context = super().get_context_data(**kwargs)
        course = Course.objects.select_related("organization").get(pk=self.kwargs["course_id"])
        context["appContext"]["courseId"] = course.id
        context["appContext"]["courseTitle"] = course.title
        context["appContext"]["courseLanguage"] = course.language
        context["appContext"]["courseEnabled"] = course.enabled
        context["appContext"]["coursePublicUrl"] = course.public_url
        context["appContext"]["courseHasPublishedContent"] = course.has_published_content
        context["appContext"]["embeddableEnrollmentEnabled"] = embeddable_enrollment_enabled()
        context["appContext"]["customComponent"] = None
        context["appContext"]["quizDefaults"] = {
            "limitedAttempts": QUIZ_DEFAULTS.get("LIMITED_ATTEMPTS", True),
            "isBlocking": QUIZ_DEFAULTS.get("IS_BLOCKING", True),
            "hasDeadline": QUIZ_DEFAULTS.get("HAS_DEADLINE", True),
            "reminderIntervalDays": QUIZ_DEFAULTS.get("REMINDER_INTERVAL_DAYS", 3),
        }
        context["appContext"]["direction"] = "rtl" if get_language_info(course.language)["bidi"] else "ltr"
        organization_id = self.get_or_set_active_organization()
        context["appContext"]["newsletters"] = list(
            Newsletter.objects.filter(organization_id=organization_id).values("id", "title")
        )
        context["appContext"]["gateEditorComponents"] = self.get_gate_editor_components(course)
        context["page_title"] = _("Course: %(title)s") % {"title": course.title}
        return context

    def get_gate_editor_components(self, course: Course) -> List[Dict[str, Optional[str]]]:
        """
        Custom elements shown in the gate editor below the gate's settings, in order, each
        as {tagName, scriptUrl, styleUrl}, e.g. a panel that unlocks the gate when a
        payment arrives. The editor renders each one with the attributes `organization-id`,
        `course-id`, `content-id` (the gate's course content, left off while the gate is not
        saved yet) and `can-edit` ("true" or "false"). Configure via GATE_EDITOR.CUSTOM_COMPONENTS in
        settings, or override this method to choose them per course.
        """
        configured = getattr(settings, "DJANGO_EMAIL_LEARNING", {}).get("GATE_EDITOR", {}).get("CUSTOM_COMPONENTS", [])
        return [
            {
                "tagName": component["TAG_NAME"],
                "scriptUrl": component.get("SCRIPT_URL"),
                "styleUrl": component.get("STYLE_URL"),
            }
            for component in configured
        ]

    def get_locale_messages(self) -> Dict[str, str]:
        return {
            "actions": _("Actions"),
            "course_disabled": _("Disabled"),
            "course_disabled_banner": _("This course is disabled. Learners cannot be enrolled until you ENABLE_LINK."),
            "course_disabled_banner_link": _("enable it"),
            "course_disabled_banner_no_content": _(
                "This course is disabled. Add a lesson and publish it, then you can enable the course for learners."
            ),
            "course_disabled_banner_read_only": _("This course is disabled. Learners cannot be enrolled."),
            "view_public_course_page": _("Public page"),
            "copy_public_course_link": _("Copy public course link"),
            "public_course_link_copied": _("Link copied!"),
            "add_to_your_site": _("Add to your site"),
            "embed_customize_form_title": _("Customize your form"),
            "embed_code_dialog_title": _("Embed on your site"),
            "embed_code_dialog_description": _(
                "Paste these snippets into your own website's HTML to let visitors enroll directly from your site."
            ),
            "embed_script_step_title": _("1. Add this once to your site (e.g. in your footer)"),
            "embed_widget_step_title": _("2. Place this wherever you want the enrollment form to appear"),
            "embed_code_loading": _("Loading embed code..."),
            "embed_code_error": _("Couldn't load the embed code. Please try again."),
            "copy_embed_script": _("Copy script"),
            "copy_embed_widget": _("Copy widget tag"),
            "embed_code_copied": _("Copied!"),
            "embed_preview_title": _("Preview"),
            "embed_include_course_title": _("Show course title"),
            "embed_include_course_image": _("Show course image"),
            "embed_include_newsletter_check": _("Include newsletter subscribe checkbox"),
            "embed_button_bg_color_label": _("Button background"),
            "embed_button_text_color_label": _("Button text color"),
            "close": _("Close"),
            "enable_course": _("Enable COURSE_NAME"),
            "course_enable_confirmation": _("Are you sure you want to enable the course COURSE_NAME?"),
            "continue": _("Continue"),
            "server_error": _("Server error occurred. Please try again later."),
            "enroll_learner": _("Enroll Learner"),
            "enrollment_success": _("Learner enrolled successfully."),
            "imported_from_google_success": _("Learners imported from Google Workspace successfully."),
            "manual_email": _("Manual Email"),
            "from_google_workspace": _("Import from Google Workspace"),
            "manual_email_description": _("Enroll one learner by email address"),
            "from_google_workspace_menu_description": _("Import users from your Workspace domain"),
            "google_workspace_description": _(
                "If you are an administrator of a Google Workspace domain, you can import users from your"
                " domain into the platform and enroll them in this course."
            ),
            "authorize_description": _(
                "We need read-only access to your Google Workspace user directory to get started."
            ),
            "authorize_button": _("Authorize with Google"),
            "published": _("Published"),
            "type": _("Type"),
            "waiting_time": _("Send Delay"),
            "title": _("Title"),
            "add_quiz": _("Add Quiz"),
            "add_assignment": _("Add Assignment"),
            "add_decision": _("Add Decision"),
            "send_lesson_to_yourself": _("Send it to yourself"),
            "add_lesson": _("Add Lesson"),
            "lesson": _("Lesson"),
            "quiz": _("Quiz"),
            "assignment": _("Assignment"),
            "decision": _("Decision"),
            "gate": _("Gate"),
            "track": _("Track"),
            "add_lesson_description": _("Content emailed to learners"),
            "add_quiz_description": _("Questions to check understanding"),
            "add_assignment_description": _("Work learners submit for review"),
            "add_decision_description": _("Let learners choose their path"),
            "add_gate_description": _("Hold learners until something outside the course happens"),
            "add_track_description": _("A separate path through the course"),
            "add": _("Add"),
            "new_lesson": _("New Lesson"),
            "update_lesson": _("Update Lesson"),
            "new_quiz": _("New Quiz"),
            "update_quiz": _("Update Quiz"),
            "editing": _("Editing..."),
            "edit_with_ai": _("Edit with AI"),
            "ai_edit_hint": _('Tip: select a paragraph above, then choose "Edit with AI" to have it rewritten.'),
            "ai_suggestion_label": _("AI suggestion"),
            "ai_suggestion_review_note": _("AI-generated text can be inaccurate — please review it before accepting."),
            "ai_edit_accept": _("Accept"),
            "ai_edit_reject": _("Reject"),
            "ai_edit_error": _("Couldn't edit this text with AI. Please try again."),
            "ai_edit_error_too_long": _("This selection is too long for AI editing. Try selecting a shorter block."),
            "ai_edit_error_too_short": _("This selection is too short for AI editing. Try selecting more text."),
            "lesson_title": _("Lesson Title"),
            "blocking_quiz": _("Blocking Quiz"),
            "blocking_assignment": _("Blocking Assignment"),
            "blocking_quiz_tooltip": _(
                "If enabled, learners must pass the quiz to continue receiving course content."
                " For practice quizzes that don't gate content, you can disable this option"
                " so learners can continue with the course regardless of their quiz performance."
            ),
            "blocking_assignment_tooltip": _(
                "If enabled, learners must submit the assignment, and the assignment must be approved by"
                " an instructor before they can continue receiving course content."
            ),
            "lesson_waiting_tooltip": _(
                "How long to wait after the previous item is sent before delivering this lesson."
                " Each delay is relative to the previous item, not to enrollment."
            ),
            "upload": _("Upload"),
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
            "days": _("Days"),
            "hours": _("Hours"),
            "back": _("Back"),
            "cancel": _("Cancel"),
            "delete": _("Delete"),
            "save_lesson": _("Save Lesson"),
            "lesson_saved_success": _("Lesson content saved successfully."),
            "lesson_unsaved_changes_hint": _("You have unsaved changes."),
            "save_quiz": _("Save Quiz"),
            "quiz_title": _("Quiz Title"),
            "assignment_title": _("Assignment Title"),
            "new_assignment": _("New Assignment"),
            "update_assignment": _("Update Assignment"),
            "new_decision": _("New Decision"),
            "update_decision": _("Update Decision"),
            "decision_prompt": _("Question"),
            "decision_prompt_help": _("What learners are asked. Each answer can send them down a different track."),
            "decision_options": _("Answers"),
            "decision_option_label": _("Answer %(number)s"),
            "decision_add_option": _("Add answer"),
            "decision_remove_option": _("Remove answer"),
            "decision_move_option_up": _("Move answer up"),
            "decision_move_option_down": _("Move answer down"),
            "save_decision": _("Save Decision"),
            "decision_settings": _("Decision Settings"),
            "decision_tab_question": _("Question"),
            "decision_title_required": _("A decision needs a title."),
            "decision_prompt_required": _("A decision needs a question."),
            "decision_options_required": _("A decision needs at least two answers, and none of them can be empty."),
            "decision_save_failed": _("Could not save the decision."),
            "new_gate": _("New Gate"),
            "update_gate": _("Update Gate"),
            "save_gate": _("Save Gate"),
            "gate_intro": _(
                "Learners who reach a gate wait there until it is unlocked - through the API, or by an admin "
                "from the learners page - so the rest of the course can depend on a payment, an account being "
                "created or a form being submitted."
            ),
            "gate_title_help": _(
                "What learners wait for, e.g. Payment. Shown on the public course page next to the lessons it locks."
            ),
            "gate_key": _("Key"),
            "gate_key_help": _(
                "Names this gate in the unlock API. Letters, numbers, hyphens and underscores; unique within the "
                "course. Changing it breaks integrations that use the old key."
            ),
            "gate_message": _("Message to learners"),
            "gate_message_help": _(
                "Emailed when a learner reaches the gate, e.g. with a payment link. Leave empty to send nothing."
            ),
            "gate_unlocked_message_toggle": _("Email learners when the gate unlocks"),
            "gate_unlocked_message_toggle_help": _(
                "Sent as soon as the gate is unlocked for a learner, e.g. to confirm their payment, even if "
                "they haven't reached it yet. Not sent when the gate times out."
            ),
            "gate_unlocked_subject": _("Subject"),
            "gate_unlocked_subject_help": _("Leave empty to use the gate's title."),
            "gate_unlocked_message": _("Message when unlocked"),
            "gate_settings": _("Gate Settings"),
            "gate_timeout": _("Timeout"),
            "gate_timeout_tooltip": _(
                "How long to wait for an unlock, counted from when the learner reaches the gate. "
                "Off means they wait indefinitely."
            ),
            "gate_timeout_action": _("When it times out"),
            "gate_timeout_deactivate": _("Deactivate the enrollment"),
            "gate_timeout_continue": _("Continue past the gate"),
            "gate_title_required": _("A gate needs a title."),
            "gate_key_required": _("A gate needs a key."),
            "gate_key_invalid": _("Use only letters, numbers, hyphens and underscores."),
            "gate_save_failed": _("Could not save the gate."),
            "gate_saved_success": _("Gate saved."),
            "decision_branching_help": _(
                "Send learners down a track by the answer they pick. Rules are checked in order; the first that "
                "matches wins. Without rules, every learner continues to the next content."
            ),
            "assignment_submission_required": _(
                "At least one type of submission is required for the assignment."
                " Please enable text submission, file submission, or both."
            ),
            "add_question": _("Add Question"),
            "quiz_settings": _("Quiz Settings"),
            "waiting_period": _("Send Delay"),
            "limited_attempts": _("Limited Attempts"),
            "unlimited_attempts": _("Unlimited Attempts"),
            "two_attempts": _("2 Attempts"),
            "practice_quiz": _("Practice Quiz"),
            "limited_attempts_tooltip": _(
                "If limited attempts is enabled, learners only have 2 attempts to pass the quiz."
                " After 2 failed attempts, they will fail the course and need to restart it."
                " If limited attempts is disabled, learners can retry the quiz as many times as needed"
                " until they pass."
            ),
            "quiz_2_attempts_sub_note": _(
                "Learners only have 2 attempts to pass the quiz. After 2 failed attempts,"
                " they will fail the course and need to restart it."
            ),
            "quiz_unlimited_attempts_sub_note": _(
                "Learners can retry the quiz as many times as needed until they pass."
            ),
            "quiz_waiting_tooltip": _("Time to wait after the previous content delivery before sending this quiz"),
            "required_score": _("Required Score to Pass (%)"),
            "score_tooltip": _("Minimum percentage score required to pass this quiz"),
            "period": _("Period"),
            "period_tooltip": _(
                "How long to wait after the previous item is sent before delivering this quiz."
                " Each delay is relative to the previous item, not to enrollment."
            ),
            "percentage": _("Percentage"),
            "quiz_deadline": _("Deadline to Complete Quiz"),
            "assignment_deadline": _("Deadline to Complete Assignment"),
            "deadline_tooltip": _("Maximum time allowed to complete the quiz or assignment"),
            "question_selection_strategy": _("Selection Strategy"),
            "question_selection_strategy_tooltip": _(
                "Choose how questions are selected for each quiz attempt. If the total number of questions"
                " is fewer than 6, all questions will be used even if 'Random Questions' is selected."
            ),
            "all_questions": _("All Questions"),
            "random_questions": _("Random Questions"),
            "question": _("Question"),
            "add_option": _("Add Option"),
            "option_text": _("Option Text"),
            "options": _("Options"),
            "correct_answer": _("Correct Answer"),
            "quiz_title_empty": _("Quiz title cannot be empty."),
            "at_least_one_question": _("Quiz must have at least one question"),
            "at_least_two_options": _("Question QUESTION_NUMBER must have at least two answer options"),
            "at_least_one_correct": _("Question QUESTION_NUMBER must have at least one correct answer"),
            "fix_errors": _("Please fix the errors in the form before submitting."),
            "lesson_title_required": _("Lesson title is required."),
            "lesson_content_required": _("Lesson content is required."),
            "delete_content_confirmation": _("Are you sure you want to delete the content: CONTENT_TITLE?"),
            "content_delete_failed": _("Failed to delete content. Please try again."),
            "total_enrollments": _("Total Enrollments"),
            "unverified": _("Unverified"),
            "active": _("Active"),
            "deactivated": _("Deactivated"),
            "completed": _("Completed"),
            "enrollments_distribution": _("Enrollments Distribution"),
            "weekly_enrollments": _("Weekly Enrollments"),
            "tab_manage_course_content": _("Manage Course Content"),
            "tab_submitted_assignments": _("Submitted Assignments"),
            "tab_course_analytics": _("Course Analytics"),
            "submitted_assignments_tab_info": _("Submitted assignments will be available in this section."),
            "pending_filter_chip": _("Pending Review"),
            "show_pending_only": _("Show Pending Only"),
            "submitted_at": _("Submitted At"),
            "reviewed_at": _("Reviewed At"),
            "reviewed_by": _("Reviewed By"),
            "status": _("Status"),
            "pending_review": _("Pending Review"),
            "approved": _("Approved"),
            "rejected": _("Rejected"),
            "requesting_changes": _("Requesting Changes"),
            "no_submitted_assignments": _("No submitted assignments found."),
            "submitted_assignment_details": _("Submitted Assignment Details"),
            "feedbacks": _("Feedbacks"),
            "no_feedbacks_yet": _("No feedbacks yet."),
            "unable_to_load_submission_details": _("Unable to load submission details."),
            "course_analytics_tab_info": _("Course analytics are shown below."),
            "quiz_tab_questions": _("Questions"),
            "quiz_tab_analytics": _("Analytics"),
            "quiz_tab_branching": _("Branching"),
            "add_track": _("Add Track"),
            "new_track": _("New Track"),
            "edit_track": _("Edit Track"),
            "delete_track": _("Delete Track"),
            "track_name": _("Track name"),
            "track_name_required": _("A track needs a name."),
            "track_branches_off": _("Branches off"),
            "track_rejoins_at": _("Rejoins the course at"),
            "track_form_help": _(
                "A track is a separate path through the course. Learners reach it through a routing rule"
                " on a quiz, and continue at the rejoin point once they have finished it."
            ),
            "main_path": _("Main path"),
            "ends_the_course": _("Ends the course"),
            "rejoins_at": _("Rejoins at TITLE"),
            "move_to_track": _("Move to"),
            "unrouted_tracks": _("Tracks no rule routes onto yet"),
            "also_reached_from": _("Also reached from: SOURCES"),
            "branch_condition_passed": _("If passed"),
            "branch_condition_failed": _("If failed"),
            "branch_condition_score_gte": _("If score ≥ THRESHOLD"),
            "branch_condition_score_lt": _("If score < THRESHOLD"),
            "branch_condition_default": _("Otherwise"),
            "branch_condition_option_selected": _('If answered "OPTION"'),
            "condition_passed": _("Passed"),
            "condition_failed": _("Failed"),
            "condition_score_gte": _("Score at least"),
            "condition_score_lt": _("Score below"),
            "condition_default": _("Otherwise"),
            "condition_option_selected": _("Answered"),
            "rule_option": _("Answer"),
            "rule_option_required": _("Choose which answer each rule matches."),
            "branching_rules_help": _(
                "Rules are checked from top to bottom and the first match decides where the learner goes."
                " If no rule matches, the learner continues on their current path."
            ),
            "branching_no_tracks": _(
                "This course has no tracks yet. Add a track from the course content page, then come back"
                " to route learners onto it."
            ),
            "add_rule": _("Add rule"),
            "save_rules": _("Save rules"),
            "rules_saved": _("Routing rules saved."),
            "rules_save_failed": _("Could not save the routing rules."),
            "rule_condition": _("When"),
            "rule_threshold": _("Score"),
            "rule_target": _("Send to"),
            "move_rule_up": _("Move rule up"),
            "move_rule_down": _("Move rule down"),
            "remove_rule": _("Remove rule"),
            "branch_point_attempts_note": _(
                "This quiz routes learners by their result: the first submission decides the route, so"
                " attempts are not limited and there is no retry."
            ),
            "track_save_failed": _("Could not save the track."),
            "track_delete_confirm": _(
                "Delete the track TRACK? It must be empty first, and any rules routing onto it are removed too."
            ),
            "track_delete_failed": _("Could not delete the track."),
            "content_move_failed": _("Could not move the content."),
            "content_reorder_failed": _("Could not reorder the content."),
            "branching_load_failed": _("Could not load the routing rules."),
            "rule_threshold_required": _("A score rule needs a score between 0 and 100."),
            "save_track": _("Save Track"),
            "course_view_table": _("Table"),
            "course_view_flow": _("Flow"),
            "map_otherwise": _("Otherwise"),
            "map_not_submitted": _("If not submitted"),
            "map_unreached": _("No rule routes here"),
            "map_course_complete": _("Course complete"),
            "map_empty_track": _("No content - skips ahead"),
            "not_published": _("Not published"),
            "track_breakdown_title": _("Tracks"),
            "track_breakdown_help": _(
                "Learners are routed onto a track by a rule, and finish it by moving on past it"
                " or completing the course."
            ),
            "track_routed": _("Routed onto it"),
            "track_finished": _("Finished"),
            "track_still_on": _("Still on it"),
            "track_left": _("Left the course"),
            "track_breakdown_load_failed": _("Could not load the track numbers."),
            "content_track": _("Track"),
            "content_track_help": _(
                "Main path content reaches every learner. Content on a track only reaches learners a routing rule"
                " sends there."
            ),
            "quiz_analytics_load_failed": _("Unable to load quiz analytics."),
            "quiz_analytics_no_data": _(
                "No quiz submissions have been recorded yet. Statistics appear here once learners start submitting."
            ),
            "quiz_analytics_basis": _(
                "Based on each learner's first attempt only. Later attempts are excluded because a"
                " non-blocking quiz reveals the correct answers after the first submission."
            ),
            "quiz_analytics_legacy_note": _(
                "LEGACY_COUNT earlier submission(s) were recorded before per-question detail was"
                " captured and cannot be included."
            ),
            "quiz_analytics_shared_warning": _(
                "This quiz is used by more than one course, so the figures below combine those"
                " courses' audiences: SHARED_COURSES"
            ),
            "quiz_analytics_low_sample": _("Too few responses to show percentages (fewer than MIN_RESPONSES)."),
            "quiz_analytics_counted": _("First attempts counted"),
            "quiz_analytics_total_submissions": _("Total submissions"),
            "quiz_analytics_repeat_attempts": _("Repeat attempts"),
            "quiz_analytics_asked": _("Asked"),
            "quiz_analytics_answered": _("Answered"),
            "quiz_analytics_skipped": _("Skipped"),
            "quiz_analytics_correct": _("Correct"),
            "quiz_analytics_correct_rate": _("Correct rate"),
            "quiz_analytics_chose": _("Chose this"),
            "quiz_analytics_not_asked": _("Not shown to any learner yet."),
            "quiz_analytics_multiple_choice": _("Multiple choice"),
            "quiz_analytics_correct_definition": _(
                "A question counts as correct only when the learner selected exactly the correct"
                " options, so this figure is stricter than the partial-credit score learners see."
            ),
            "unsaved_changes_warning": _("You have unsaved changes. Are you sure you want to leave without saving?"),
            "close_without_saving": _("Close without saving"),
            "required_score_blocking": _(
                "A blocking quiz must have a required score greater than 0% to ensure learners"
                " can pass and continue with the course."
            ),
            "deadline_cannot_be_zero": _(
                "Deadline cannot be 0 when deadline is enabled. Set a positive number of days or disable the deadline."
            ),
            "reminder_interval_days": _("Reminder Interval Days"),
            "reminder_interval_days_tooltip": _(
                "When there is no deadline, you can define a reminder interval to specify"
                " how often learners should receive reminder emails to complete the item."
                " A maximum of 3 reminders are sent, and they stop once the learner completes it."
                " Setting to 0 means no reminder emails will be sent."
            ),
            "assignment_description": _("Assignment Description"),
            "assignment_description_required": _("Assignment description is required."),
            "assignment_title_required": _("Assignment title is required."),
            "save_assignment": _("Save Assignment"),
            "assignment_saved_success": _("Assignment saved successfully."),
            "assignment_waiting_tooltip": _(
                "How long to wait after the previous item is sent before delivering this assignment."
                " Each delay is relative to the previous item, not to enrollment."
            ),
            "no_deadline": _("No Deadline"),
            "requires_text_submission": _("Requires Text Submission"),
            "requires_file_submission": _("Requires File Submission"),
            "save_failed": _("Unable to save. Please try again."),
            "question_cannot_be_empty": _("Question QUESTION_NUMBER cannot be empty."),
            "error_creating_quiz": _("Error creating quiz. Please try again."),
            "error_updating_quiz": _("Error updating quiz. Please try again."),
            "reminder_interval_days_required": _(
                "Reminder interval days must be greater than 0 when reminders are enabled."
            ),
            "course_title": _("Course Title"),
            "course_description": _("Course Description"),
            "target_audience": _("Target Audience"),
            "course_price_section": _("Price"),
            "course_price_section_helper_text": _(
                "Optional. Shown above the enroll button on the public course page. Leave the price empty"
                " to show none. Only the price is shown; taking payments is up to you, for example"
                " behind an enrollment or content gate."
            ),
            "course_price": _("Price"),
            "course_price_currency": _("Currency"),
            "course_price_subtitle": _("Price subtitle"),
            "course_price_subtitle_helper_text": _(
                "Optional helper text shown under the price, so learners understand how the price applies:"
                ' for example "Paid from the first lesson", "First 3 lessons free, then paid",'
                ' or "One-time payment".'
            ),
            "course_price_invalid": _("Enter an amount of 0 or more, with at most two digits after the decimal point."),
            "course_price_currency_required": _("Choose the currency of the price."),
            "course_price_requires_amount": _("Enter a price to show a subtitle."),
            "course_is_public": _("Public Course"),
            "course_is_public_helper_text": _(
                "Public courses are visible on your organization's public pages."
                " Turn this off to keep the course private."
            ),
            "course_is_public_disabled_helper_text": _(
                "Courses can't be made public because your organization itself isn't public."
                " Make your organization public first to enable this option."
            ),
            "course_send_certificate": _("Send Certificate on Completion"),
            "course_send_certificate_helper_text": _(
                "When enabled, learners will receive a certificate email upon completing this course."
            ),
            "certificate_fields": _("Certificate Fields"),
            "add_certificate_field": _("Add Field"),
            "certificate_fields_helper_text": _(
                "Add up to 4 optional label/value pairs printed on the certificate, for example"
                ' "CPD Points" / "5", "Level" / "Advanced", or "Study Hours" / "8". Each certificate keeps'
                " the values as they were when it was issued, so later edits don't change certificates"
                " already awarded."
            ),
            "certificate_field_label": _("Label"),
            "certificate_field_value": _("Value"),
            "certificate_field_label_required_helper_text": _(
                "A label is required when a certificate field value is provided."
            ),
            "certificate_field_value_required_helper_text": _(
                "A value is required when a certificate field label is provided."
            ),
            "course_settings_tab": _("Settings"),
            "course_emails_tab": _("Enrollment & welcome emails"),
            "enrollment_confirmation": _("Enrollment confirmation"),
            "enrollment_confirmation_link": _("Email link"),
            "enrollment_confirmation_link_help": _(
                "Learners confirm their enrollment by clicking the link in the verification email."
            ),
            "enrollment_confirmation_gate": _("Enrollment gate"),
            "enrollment_confirmation_gate_help": _(
                "The enrollment waits until your system unlocks the enrollment gate through the API,"
                " for example once a payment clears, or an admin confirms it."
            ),
            "enrollment_gate_key": _("Enrollment gate key"),
            "enrollment_gate_key_help": _(
                "Name this key in the unlock API call to confirm an enrollment."
                " It must differ from the keys of the gates in the course."
            ),
            "enrollment_gate_key_required": _("Enter a key for the enrollment gate."),
            "enrollment_gate_key_invalid": _("Use only letters, numbers, hyphens and underscores."),
            "enrollment_email": _("Enrollment email"),
            "enrollment_email_help": _(
                "Sent as soon as a learner enrolls. Tell them what their enrollment is waiting for, and add"
                " a button to your payment page that carries their enrollment ID."
                " Leave the message empty to send nothing."
            ),
            "enrollment_email_link_mode_info": _(
                "Learners receive the built-in verification email with their confirmation link."
                " Switch to an enrollment gate to write your own enrollment email."
            ),
            "enrollment_reminder_enabled": _("Send a reminder"),
            "enrollment_reminder_enabled_help": _(
                "Email the learner once if their enrollment is still waiting a day after they enrolled."
            ),
            "enrollment_reminder_email": _("Reminder email"),
            "enrollment_reminder_email_help": _(
                "Sent once to learners whose enrollment is still waiting. Add a button to the page where they"
                " complete it. Leave the message empty to send nothing."
            ),
            "enrollment_reminder_link_mode_info": _(
                "Learners who haven't verified a day after enrolling are sent one built-in reminder with a fresh"
                " verification link."
            ),
            "welcome_email": _("Welcome email"),
            "welcome_email_help": _("Sent once the enrollment is confirmed, just before the course starts."),
            "email_subject": _("Subject"),
            "restore_default_email": _("Restore default"),
            "email_placeholders_help": _("Placeholders, filled in as each email is sent:"),
            "course_show_organization_footer": _("Show organization branding in email footer"),
            "course_show_organization_footer_helper_text": _(
                "Add your organization's name and social links to the footer of this course's emails."
            ),
            "course_from_email": _("Send course emails from"),
            "course_from_email_platform_option": _("Platform default"),
            "course_from_email_organization_option": _("Organization address"),
            "course_from_email_platform_helper": _("Course emails are sent from ADDRESS."),
            "course_from_email_organization_helper": _("Course emails are sent from ADDRESS."),
            "course_from_email_organization_disabled_helper": _(
                "Sending from your organization's own address requires this installation"
                " to enable a domain-wide sending domain first."
            ),
            "course_from_email_organization_amp_note": _(
                "If this course sends AMP (dynamic) emails, Gmail only renders them for domains registered with Google."
            ),
            "course_from_email_organization_amp_note_link": _("Register for Gmail dynamic email"),
            "external_references": _("External References"),
            "add_external_reference": _("Add Reference"),
            "external_references_helper_text": _(
                "Add up to 10 optional links, such as docs, repos, or supporting resources. These are shown to"
                " learners on the course's public page before they enroll."
            ),
            "reference_name": _("Reference Name"),
            "reference_url": _("Reference URL"),
            "remove": _("Remove"),
            "course_slug": _("Course Slug"),
            "course_language": _("Course Language"),
            "slug_tooltip": _(
                "The slug is a unique identifier for the course used in URLs and API endpoints."
                " It should be lowercase, contain no spaces (use hyphens instead), and be unique"
                " across all courses for your organization. Once set, the slug cannot be changed."
            ),
            "slug_no_space": _("Slug cannot contain spaces. Use hyphens instead."),
            "add_newsletter": _("Link Newsletter"),
            "newsletter_tooltip": _(
                "Link this course to a newsletter. Subscribers of the linked newsletter can be automatically"
                " enrolled when the auto-enroll feature is enabled."
            ),
            "new_newsletter": _("New Newsletter"),
            "newsletter": _("Newsletter"),
            "newsletter_title": _("Title"),
            "newsletter_language": _("Language"),
            "newsletter_create_error": _("Failed to create newsletter. Please try again."),
            "add_imap_connection": _("Add IMAP Connection"),
            "imap_connection_tooltip": _(
                "You don't need an IMAP connection to build your course, but you will need one if you want"
                " your users to interact via email. For example, they can enroll, verify their enrollmnent"
                " or drop out just by sending a message. This is a great solution if your audience has"
                " limited platform access."
            ),
            "new_imap_connection": _("New IMAP Connection"),
            "imap_connection": _("IMAP Connection"),
            "email": _("Email"),
            "password": _("Password"),
            "server": _("Server"),
            "port": _("Port"),
            "private": _("Private"),
            "title_required_helper_text": _("The course title is required."),
            "description_required_helper_text": _("The course description is required."),
            "description_max_length_helper_text": _("The course description must be 1000 characters or fewer."),
            "description_char_limit_helper_text": _("COUNT/1000 characters used."),
            "reference_name_required_helper_text": _("A reference name is required when a reference link is provided."),
            "reference_url_required_helper_text": _(
                "A valid reference URL is required when a reference name is provided."
            ),
            "slug_required_helper_text": _("The course slug is required."),
            "language_required_helper_text": _("The course language is required."),
            "email_required_helper_text": _("The email is required."),
            "password_required_helper_text": _("The password is required."),
            "server_required_helper_text": _("The server is required."),
            "port_required_helper_text": _("The port is required."),
            "invalid_port_helper_text": _("The port must be a valid number."),
            "invalid_email_helper_text": _("The email must be a valid email address."),
            "upload_button_label": _("Upload Image"),
            "remove_image": _("Remove Image"),
            "uploaded_image_alt": _("Course Image"),
            "add_folder_helper_text": _(
                "Add folders to fetch emails from. The 'inbox' folder is required and will always be included."
            ),
            "add_instructors": _("Add Instructors"),
            "instructors_tooltip": _(
                "Assign instructors from your organization to this course."
                " Instructors can review and approve learner assignment submissions."
            ),
            "select_instructors": _("Select Instructors"),
            "new_instructor": _("New Instructor"),
            "instructor_email": _("Instructor Email"),
            "instructor_display_name": _("Display Name"),
            "instructor_display_name_required": _("Display name is required for instructors."),
            "instructor_photo": _("Instructor Photo"),
            "add_instructor": _("Add Instructor"),
            "instructor_add_failed": _("Failed to add instructor. Please try again."),
            "none": _("None"),
            "imap_connection_failed": _("Failed to create IMAP connection. Please try again."),
            "folder_name_cannot_be_empty": _("Folder name cannot be empty."),
            "folder_already_added": _("Folder already added."),
            "add_folder": _("Add folder"),
            "inbox_required_helper_text": _("'inbox' is required and cannot be removed."),
            "update": _("Update"),
            "create": _("Create"),
            "tab_course_info": _("Course Info"),
            "tab_info": _("Info"),
            "edit": _("Edit"),
            "more_actions": _("More actions"),
            "course_updated_successfully": _("Course updated successfully."),
        }

    def get_app_context(self) -> Dict[str, Any]:
        return {}
