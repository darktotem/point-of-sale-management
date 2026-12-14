"""Time helpers. Shops think in local time (Nairobi); the database stores UTC."""
import os
from datetime import date, datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    LOCAL_TZ = ZoneInfo(os.getenv("APP_TIMEZONE", "Africa/Nairobi"))
except Exception:  # tzdata missing (common on Windows): fall back to UTC+3
    LOCAL_TZ = timezone(timedelta(hours=3))


def local_now() -> datetime:
    return datetime.now(LOCAL_TZ)


def local_today() -> date:
    return local_now().date()


def to_utc(dt: datetime) -> datetime:
    """Naive datetimes are assumed to be local time."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=LOCAL_TZ)
    return dt.astimezone(timezone.utc)


def day_bounds(date_from=None, date_to=None):
    """UTC [start, end) covering whole local days. Defaults to today."""
    first = date_from or local_today()
    last = date_to or first
    start = datetime.combine(first, time.min, tzinfo=LOCAL_TZ)
    end = datetime.combine(last + timedelta(days=1), time.min, tzinfo=LOCAL_TZ)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)