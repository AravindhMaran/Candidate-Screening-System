from datetime import UTC, datetime


def now() -> datetime:
    """The current time. Call it as clock.now(), so tests can control the time."""
    return datetime.now(UTC)
