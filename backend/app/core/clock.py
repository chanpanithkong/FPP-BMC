"""Server clock. All deadline decisions go through now(), so tests can move time."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Phnom_Penh")
_frozen: datetime | None = None


def now() -> datetime:
    return _frozen or datetime.now(timezone.utc)


def today() -> date:
    """LOC-03: business dates are evaluated in Asia/Phnom_Penh."""
    return now().astimezone(LOCAL_TZ).date()


def freeze(at: datetime | None) -> None:
    """Test hook only."""
    global _frozen
    _frozen = at
