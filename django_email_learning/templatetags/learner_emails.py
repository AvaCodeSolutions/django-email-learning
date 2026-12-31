from django import template
from django.utils.html import conditional_escape
from django.utils.safestring import SafeString, mark_safe
from django.utils.translation import gettext, gettext_noop

register = template.Library()

# Translators: link_start and link_end surround the words that become the link.
UNSUBSCRIBE = gettext_noop("You can %(link_start)sunsubscribe from this course%(link_end)s at any time.")
UNSUBSCRIBE_FALLBACK = gettext_noop(
    'If you wish to unsubscribe from this course, please <a href="%(unsubscribe_link)s"'
    ' class="color-brand" style="text-decoration: none;">click here</a>'
)


@register.simple_tag
def unsubscribe_sentence(unsubscribe_link: str) -> SafeString:
    """The sentence in a course email that links to the unsubscribe page.

    Translation catalogs belong to the project using this library. Where one translates only
    `UNSUBSCRIBE_FALLBACK`, that translation is used rather than `UNSUBSCRIBE` in English:
    nobody should have to unsubscribe in a language they don't read.
    """
    link = conditional_escape(unsubscribe_link)
    sentence, fallback = gettext(UNSUBSCRIBE), gettext(UNSUBSCRIBE_FALLBACK)
    if sentence == UNSUBSCRIBE and fallback != UNSUBSCRIBE_FALLBACK:
        fallback = fallback.replace(' style="text-decoration: none;"', "")
        return mark_safe(fallback % {"unsubscribe_link": link} + ".")  # nosec B308 B703
    values = {"link_start": f'<a href="{link}" class="color-brand">', "link_end": "</a>"}
    return mark_safe(sentence % values)  # nosec B308 B703
