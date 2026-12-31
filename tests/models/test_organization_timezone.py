import pytest
from django.core.exceptions import ValidationError

from django_email_learning.models import Organization
from django_email_learning.services import timezones
from django_email_learning.services.timezones import timezone_choices, timezone_names


@pytest.fixture
def known_timezones(monkeypatch):
    """A fixed list, because some systems leave the legacy names out of theirs."""
    names = {"Europe/Amsterdam", "Asia/Tokyo", "UTC", "US/Eastern", "EST", "Factory", "localtime"}
    monkeypatch.setattr(timezones, "available_timezones", lambda: names)
    timezone_names.cache_clear()
    timezone_choices.cache_clear()
    yield
    timezone_names.cache_clear()
    timezone_choices.cache_clear()


def test_effective_timezone_falls_back_to_the_setting(db, settings):
    settings.TIME_ZONE = "Europe/London"
    organization = Organization.objects.create(name="Acme")
    assert organization.timezone == ""
    assert organization.effective_timezone == "Europe/London"

    organization.timezone = "Asia/Tokyo"
    organization.save()
    organization.refresh_from_db()
    assert organization.effective_timezone == "Asia/Tokyo"


def test_an_unknown_timezone_is_not_saved(db):
    with pytest.raises(ValidationError) as error:
        Organization.objects.create(name="Acme", timezone="Mars/Phobos")
    assert "timezone" in error.value.message_dict


def test_choices_leave_out_legacy_names_that_are_still_valid(known_timezones):
    assert timezone_choices() == ("UTC", "Asia/Tokyo", "Europe/Amsterdam")
    assert timezone_names() == {"UTC", "Asia/Tokyo", "Europe/Amsterdam", "US/Eastern", "EST"}


def test_choices_from_this_system_are_valid():
    choices = timezone_choices()
    assert choices[0] == "UTC"
    assert "Europe/Amsterdam" in choices
    assert set(choices) <= timezone_names()
