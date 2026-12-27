"""The language learners are addressed in: that of the course, or newsletter, they signed up for.

Emails are rendered by jobs, by requests of staff and by requests of learners, so the
language that happens to be active says nothing about the one the learner reads.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Optional

from django.conf import settings
from django.utils.translation import (
    get_language,
    get_supported_language_variant,
    gettext,
    gettext_noop,
    override,
)

if TYPE_CHECKING:
    from django_email_learning.models import Course, Newsletter

# A few of the strings learners see. A project that translates any of them into a language
# has a catalog for it.
SAMPLES = (
    gettext_noop("Verify your enrollment"),
    gettext_noop("Enrollment Verified"),
    gettext_noop("Finalize your Certificate"),
    gettext_noop("You can now close this window."),
    gettext_noop("Confirm your newsletter subscription"),
)


def _samples_in(language: str) -> list[str]:
    with override(language):
        return [gettext(sample) for sample in SAMPLES]


def _is_translated(language: str) -> bool:
    if language == "en" or language.startswith("en-") or language == settings.LANGUAGE_CODE:
        return True
    # Django falls back to LANGUAGE_CODE for a string the catalog lacks.
    return _samples_in(language) != _samples_in(settings.LANGUAGE_CODE)


def _language_to_activate(language: str) -> Optional[str]:
    try:
        # Only a language in LANGUAGES has working URLs under i18n_patterns.
        supported = get_supported_language_variant(language)
    except LookupError:
        return None
    if supported == "en" and (get_language() or "").startswith("en-"):
        # Keeps the project's own English, such as the date format of en-gb.
        return None
    return supported if _is_translated(supported) else None


@contextmanager
def language_of(source: "Course | Newsletter | None") -> Iterator[None]:
    """Render what a learner receives in the language of `source`.

    Text direction and date formats follow, as they do for any active language. The active
    language is kept when the project does not support or translate that of `source`:
    otherwise the untranslated text would be labelled, and laid out, as a language it is
    not in. It is also kept when there is no `source`.
    """
    language = _language_to_activate(source.language) if source else None
    if language is None:
        yield
        return
    with override(language):
        yield
