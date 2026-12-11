from __future__ import annotations

import itertools
from datetime import datetime, timezone

import pytest

from report_scheduler import ReportScheduler


class FakeClock:
    """Mutable clock so tests never depend on wall time."""

    def __init__(self, moment: datetime) -> None:
        self.moment = moment

    def __call__(self) -> datetime:
        return self.moment

    def set(self, moment: datetime) -> None:
        self.moment = moment


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc))


@pytest.fixture
def scheduler(clock: FakeClock) -> ReportScheduler:
    counter = itertools.count(1)
    return ReportScheduler(
        clock=clock,
        id_factory=lambda: f"sched-{next(counter)}",
    )
