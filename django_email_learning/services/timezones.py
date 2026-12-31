"""The timezone names an organization can choose from (see Organization.timezone)."""

from functools import cache
from zoneinfo import available_timezones

# In the timezone database, but not places: "Factory" stands for "not configured" and
# "localtime" for the server's own setting. Browsers know neither.
_NOT_A_TIMEZONE = frozenset({"Factory", "localtime"})

_REGIONS = (
    "Africa",
    "America",
    "Antarctica",
    "Arctic",
    "Asia",
    "Atlantic",
    "Australia",
    "Europe",
    "Indian",
    "Pacific",
)


@cache
def timezone_names() -> frozenset[str]:
    """Every IANA name this server knows. Cached, because reading them scans the
    timezone database on disk.
    """
    return frozenset(available_timezones() - _NOT_A_TIMEZONE)


@cache
def timezone_choices() -> tuple[str, ...]:
    """The names to offer in a picker: UTC, then each region's cities. Leaves out the
    legacy names, such as "US/Eastern" and "EST", which are still valid to store.
    """
    return ("UTC", *sorted(name for name in timezone_names() if name.split("/")[0] in _REGIONS))
