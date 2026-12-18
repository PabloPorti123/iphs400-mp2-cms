"""Times are stored in UTC and shown to people in US Eastern."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")


def _eastern(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(EASTERN)


def eastern(value: str | None) -> str:
    """Date and time, e.g. "Jan 1, 2026, 7:00 AM". Used in the console."""
    if not value:
        return ""
    when = _eastern(value)
    return f"{when:%b} {when.day}, {when.year}, {when.hour % 12 or 12}:{when:%M %p}"


def eastern_date(value: str | None) -> str:
    """Date only, e.g. "July 4, 2026". Used on the public site."""
    if not value:
        return ""
    when = _eastern(value)
    return f"{when:%B} {when.day}, {when.year}"
