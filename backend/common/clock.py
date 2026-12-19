"""The only place that reads the system time. Everything else calls now().

Login tokens are the exception: their library checks expiry against real time, so moving the
demo clock doesn't log anyone out.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self):
        return datetime.now(UTC)


@dataclass(frozen=True)
class FrozenClock:
    time: datetime

    def now(self):
        return self.time


_current: Clock = SystemClock()


def now() -> datetime:
    return _current.now()


def replace(clock: Clock) -> Clock:
    """Use another clock from now on. Returns the one it replaced."""
    global _current
    previous, _current = _current, clock
    return previous
