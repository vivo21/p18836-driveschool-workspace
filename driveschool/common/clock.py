"""Injectable clock helpers.

Business rules never call datetime.now() directly. They use now(), which reads
settings.DRIVESCHOOL_NOW when a test (or a local demo) pins the clock.
"""
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.utils import timezone


def now():
    override = getattr(settings, "DRIVESCHOOL_NOW", None)
    if override is None:
        return timezone.now()
    if isinstance(override, str):
        return parse_dt(override)
    if timezone.is_naive(override):
        return timezone.make_aware(override, timezone.get_current_timezone())
    return override


def parse_dt(value):
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt.astimezone(dt_timezone.utc)


def iso(dt):
    return dt.isoformat() if dt else None
