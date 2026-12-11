"""Data model for scheduled reports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ScheduleStatus(str, Enum):
    """Lifecycle of a single scheduled report."""

    ACTIVE = "active"
    EXECUTED = "executed"


@dataclass
class Schedule:
    """A one-shot report delivery planned for the next matching cron time."""

    id: str
    report_id: str
    cron: str
    recipient: str
    created_at: datetime
    status: ScheduleStatus = ScheduleStatus.ACTIVE
    last_run_at: datetime | None = None

    @property
    def is_active(self) -> bool:
        return self.status is ScheduleStatus.ACTIVE
