"""UTC helpers.

The database stores naive datetimes in UTC (SQLite drops offsets), while the API
speaks ISO-8601 with an explicit offset. These two functions are the only places
that translate between the two conventions.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current UTC time in the naive form used for storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_storage(value: datetime) -> datetime:
    """Normalise an incoming datetime to naive UTC."""
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def to_api(value: datetime) -> datetime:
    """Tag a stored datetime as UTC so it serialises with an offset."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value
