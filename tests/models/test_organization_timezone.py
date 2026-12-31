import pytest
from django.core.exceptions import ValidationError

from django_email_learning.models import Organization
from django_email_learning.services.timezones import timezone_choices, timezone_names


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


def test_choices_are_valid_and_leave_out_legacy_names():
    choices = timezone_choices()
    assert choices[0] == "UTC"
    assert set(choices) <= timezone_names()
    assert "Europe/Amsterdam" in choices
    assert "US/Eastern" not in choices
    assert "US/Eastern" in timezone_names()
