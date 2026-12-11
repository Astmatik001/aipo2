"""In-memory service that keeps track of scheduled reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Iterable
from uuid import uuid4

from .errors import ScheduleNotFoundError, ValidationError
from .models import Schedule, ScheduleStatus
from .validation import cron_matches, validate_cron, validate_email, validate_report_id

Clock = Callable[[], datetime]
IdFactory = Callable[[], str]


def utcnow() -> datetime:
    """Default clock: current time as a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def _minute(moment: datetime) -> datetime:
    return moment.replace(second=0, microsecond=0)


class ReportScheduler:
    """Stores schedules in memory and executes the ones that are due.

    The service is intentionally dependency free: time comes from an
    injected clock, ids from an injected factory, which keeps tests
    deterministic.
    """

    def __init__(
        self,
        clock: Clock | None = None,
        id_factory: IdFactory | None = None,
    ) -> None:
        self._clock: Clock = clock or utcnow
        self._id_factory: IdFactory = id_factory or (lambda: uuid4().hex[:12])
        self._schedules: dict[str, Schedule] = {}

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    def schedule_report(self, report_id: str, cron: str, recipient: str) -> Schedule:
        """Create and store a new schedule."""
        schedule = Schedule(
            id=self._id_factory(),
            report_id=validate_report_id(report_id),
            cron=validate_cron(cron),
            recipient=validate_email(recipient),
            created_at=self._clock(),
        )
        self._schedules[schedule.id] = schedule
        return schedule

    def run_due(self, now: datetime | None = None) -> list[Schedule]:
        """Execute every active schedule whose cron matches ``now``."""
        moment = now or self._clock()
        executed: list[Schedule] = []
        for schedule in self._schedules.values():
            if not schedule.is_active:
                continue
            if not cron_matches(schedule.cron, moment):
                continue
            schedule.status = ScheduleStatus.EXECUTED
            schedule.last_run_at = moment
            executed.append(schedule)
        return executed

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def get(self, schedule_id: str) -> Schedule:
        """Return a schedule by id or raise :class:`ScheduleNotFoundError`."""
        try:
            return self._schedules[schedule_id]
        except KeyError:
            raise ScheduleNotFoundError(
                f"no schedule with id {schedule_id!r}"
            ) from None

    def list_schedules(
        self,
        status: ScheduleStatus | str | None = None,
    ) -> list[Schedule]:
        """Return all schedules, optionally filtered by status."""
        schedules: Iterable[Schedule] = self._schedules.values()
        if status is not None:
            wanted = self._coerce_status(status)
            schedules = (item for item in schedules if item.status is wanted)
        return sorted(schedules, key=lambda item: (item.created_at, item.id))

    def __len__(self) -> int:
        return len(self._schedules)

    @staticmethod
    def _coerce_status(value: ScheduleStatus | str) -> ScheduleStatus:
        try:
            return ScheduleStatus(value)
        except ValueError:
            raise ValidationError(f"unknown schedule status: {value!r}") from None
