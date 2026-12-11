from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from report_scheduler import (
    ReportScheduler,
    ScheduleNotFoundError,
    ScheduleStatus,
    ValidationError,
)


def test_schedule_report_normalises_input(scheduler: ReportScheduler) -> None:
    schedule = scheduler.schedule_report(
        "  monthly-sales ", "*/15 * * * *", "Sales@Example.COM"
    )

    assert schedule.id == "sched-1"
    assert schedule.report_id == "monthly-sales"
    assert schedule.cron == "*/15 * * * *"
    assert schedule.recipient == "sales@example.com"
    assert schedule.status is ScheduleStatus.ACTIVE
    assert schedule.created_at == datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert len(scheduler) == 1


@pytest.mark.parametrize(
    ("report_id", "cron", "recipient"),
    [
        ("", "*/15 * * * *", "ops@example.com"),
        ("monthly-sales", "bad cron", "ops@example.com"),
        ("monthly-sales", "*/15 * * * *", "not-an-email"),
    ],
)
def test_schedule_report_rejects_invalid_input(
    scheduler: ReportScheduler, report_id: str, cron: str, recipient: str
) -> None:
    with pytest.raises(ValidationError):
        scheduler.schedule_report(report_id, cron, recipient)
    assert len(scheduler) == 0


def test_get_unknown_schedule_raises(scheduler: ReportScheduler) -> None:
    with pytest.raises(ScheduleNotFoundError):
        scheduler.get("does-not-exist")


def test_list_schedules_filters_by_status(scheduler: ReportScheduler, clock) -> None:
    due = scheduler.schedule_report("a", "0 9 * * *", "a@example.com")
    scheduler.schedule_report("b", "0 10 * * *", "b@example.com")

    clock.set(datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc))
    executed = scheduler.run_due()

    assert executed == [due]
    assert [item.report_id for item in scheduler.list_schedules(ScheduleStatus.ACTIVE)] == ["b"]
    assert [item.report_id for item in scheduler.list_schedules("executed")] == ["a"]
    assert len(scheduler.list_schedules()) == 2


def test_list_schedules_rejects_unknown_status(scheduler: ReportScheduler) -> None:
    with pytest.raises(ValidationError):
        scheduler.list_schedules("paused")


def test_run_due_only_executes_matching_schedules(
    scheduler: ReportScheduler, clock
) -> None:
    matching = scheduler.schedule_report("a", "*/15 * * * *", "a@example.com")
    not_matching = scheduler.schedule_report("b", "0 10 * * *", "b@example.com")

    moment = datetime(2026, 1, 5, 9, 15, 30, tzinfo=timezone.utc)
    executed = scheduler.run_due(moment)

    assert executed == [matching]
    assert matching.status is ScheduleStatus.EXECUTED
    assert matching.last_run_at == moment
    assert not_matching.status is ScheduleStatus.ACTIVE
    assert not_matching.last_run_at is None


def test_run_due_does_not_execute_the_same_schedule_twice(
    scheduler: ReportScheduler,
) -> None:
    schedule = scheduler.schedule_report("a", "*/15 * * * *", "a@example.com")
    moment = datetime(2026, 1, 5, 9, 15, tzinfo=timezone.utc)

    assert scheduler.run_due(moment) == [schedule]
    assert scheduler.run_due(moment + timedelta(minutes=15)) == []


def test_run_due_uses_injected_clock(scheduler: ReportScheduler) -> None:
    schedule = scheduler.schedule_report("a", "0 9 * * *", "a@example.com")
    assert scheduler.run_due() == [schedule]
