"""What learners receive states its language and stays readable (the library aims for WCAG 2.2 AA).

The React side of the learner pages is checked with axe in
`frontend/src/test/learnerPages.a11y.test.jsx`.
"""

import re
from pathlib import Path

import pytest
from django.core import mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation

import django_email_learning
from django_email_learning.services import jwt_service
from django_email_learning.services.command_models.send_lesson_command import SendLessonCommand
from django_email_learning.services.email_buttons import MIN_CONTRAST, contrast_ratio
from django_email_learning.templatetags import learner_emails

TEMPLATES = Path(django_email_learning.__file__).parent / "templates"
# Invites a member of an organization to the platform, so no learner receives it.
NOT_FOR_LEARNERS = {"password_reset.html"}
EMAILS = sorted(
    path.name
    for path in (TEMPLATES / "emails").glob("*.html")
    if not path.name.startswith(("_", "base")) and path.name not in NOT_FOR_LEARNERS
)
PAGES = sorted(
    str(path.relative_to(TEMPLATES))
    for folder in ("personalised", "newsletters")
    for path in (TEMPLATES / folder).glob("*.html")
)
CONTEXT = {"timeout_days": 3, "unsubscribe_link": "https://example.com/unsubscribe/?token=a&b=c"}


def _html_tag(html):
    return re.search(r"<html[^>]*>", html).group()


def _color(html, selector):
    return re.search(re.escape(selector) + r"\s*{[^}]*?(?<!-)color:\s*(#[0-9a-f]{6})", html).group(1)


@pytest.mark.parametrize("language, direction", [("de", "ltr"), ("ar", "rtl")])
@pytest.mark.parametrize("template", EMAILS)
def test_emails_state_the_language_they_are_rendered_in(template, language, direction):
    with translation.override(language):
        html = render_to_string(f"emails/{template}", CONTEXT)

    expected = f'lang="{language}" dir="{direction}"'
    assert expected in _html_tag(html)
    # Webmail that drops the <html> tag still finds it inside the body.
    assert f'<div class="background" {expected}>' in html


@pytest.mark.parametrize("template", PAGES)
def test_pages_state_the_language_they_are_rendered_in(template):
    with translation.override("ar"):
        html = render_to_string(template)

    assert 'lang="ar"' in _html_tag(html)
    if template.startswith("newsletters/"):
        assert "<main" in html


@pytest.mark.parametrize("template", EMAILS)
def test_the_colors_of_emails_have_enough_contrast(template):
    html = render_to_string(f"emails/{template}", CONTEXT)

    white, footer = "#ffffff", "#f6f7f7"  # The footer's translucent grey, over white.
    pairs = [(_color(html, ".color-brand"), white), (_color(html, ".email-muted-note"), white)]
    if not template.endswith("_amp.html"):
        pairs += [(_color(html, ".color-brand"), footer), (_color(html, ".email-credit"), footer)]
    for color, background in pairs:
        assert contrast_ratio(color, background) >= MIN_CONTRAST, f"{color} on {background}"
    # Inline copies must follow when a shared color changes.
    assert not re.search("#636eec|#7f8c8d", html, re.IGNORECASE)


@pytest.mark.parametrize(
    "template", [name for name in EMAILS if "unsubscribe_link" in (TEMPLATES / "emails" / name).read_text()]
)
def test_the_unsubscribe_link_says_what_it_does_and_is_underlined(template):
    html = render_to_string(f"emails/{template}", CONTEXT)

    assert re.search(
        r'<a href="https://example.com/unsubscribe/\?token=a&amp;b=c" class="color-brand">'
        r"unsubscribe from this course</a>",
        html,
    )
    assert re.search(r"\.email-muted-note a {\s*text-decoration: underline;", html)


def test_an_existing_translation_of_the_unsubscribe_sentence_is_still_used(monkeypatch):
    german = (
        'Zum Abmelden bitte <a href="%(unsubscribe_link)s" class="color-brand"'
        ' style="text-decoration: none;">hier klicken</a>'
    )
    catalog = {learner_emails.UNSUBSCRIBE_FALLBACK: german}
    monkeypatch.setattr(learner_emails, "gettext", lambda text: catalog.get(text, text))
    assert learner_emails.unsubscribe_sentence("https://example.com/?a=1&b=2") == (
        'Zum Abmelden bitte <a href="https://example.com/?a=1&amp;b=2" class="color-brand">hier klicken</a>.'
    )

    catalog[learner_emails.UNSUBSCRIBE] = "Sie können sich jederzeit %(link_start)svom Kurs abmelden%(link_end)s."
    assert learner_emails.unsubscribe_sentence("https://example.com/") == (
        'Sie können sich jederzeit <a href="https://example.com/" class="color-brand">vom Kurs abmelden</a>.'
    )


def test_course_content_is_marked_with_the_language_of_the_course(db, course_lesson_content):
    course = course_lesson_content.course
    course.language = "ar"
    course.save()

    SendLessonCommand(
        command_name="send_lesson", content_id=course_lesson_content.id, email="learner@example.com"
    ).execute()

    html = mail.outbox[0].alternatives[0][0]
    assert 'lang="en-us"' in _html_tag(html)
    assert f'<h2 class="email-title" lang="ar">{course_lesson_content.lesson.title}</h2>' in html
    assert re.search(r'<div lang="ar">\s*' + re.escape(course_lesson_content.lesson.content), html)


def test_the_quiz_page_has_a_title_and_the_language_of_the_course(content_delivery, anonymous_client):
    token = jwt_service.generate_jwt({"delivery_id": content_delivery.id, "delivery_hash": content_delivery.hash_value})

    response = anonymous_client.get(f"{reverse('django_email_learning:personalised:quiz_public_view')}?token={token}")

    assert f"<title>{content_delivery.course_content.quiz.title}</title>" in response.content.decode()
    assert response.context["appContext"]["contentLanguage"] == content_delivery.enrollment.course.language
