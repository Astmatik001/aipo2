# report-scheduler

A tiny, dependency-free scheduler for one-shot report deliveries.

```python
from report_scheduler import ReportScheduler

scheduler = ReportScheduler()
schedule = scheduler.schedule_report(
    report_id="monthly-sales",
    cron="0 9 1 * *",
    recipient="finance@example.com",
)

scheduler.run_due()          # executes every schedule that is due now
scheduler.list_schedules()   # active + cancelled + executed schedules

scheduler.cancel(schedule.id, reason="client opted out")
scheduler.list_schedules("cancelled")
```

## Design notes

* **Cron subset** — five fields, `*`, plain integers and `*/N` steps are
  supported. Month/weekday names and ranges are rejected by
  `validate_cron` instead of being silently ignored.
* **One-shot delivery** — a schedule moves from `active` to `executed` the
  first time its cron expression matches, so a delivery is never sent
  twice for the same schedule.
* **Cancellation** — `cancel()` moves an `active` schedule to `cancelled`,
  records `cancelled_at` and an optional `reason` (max 500 chars). The
  operation is idempotent, so the original audit trail is never
  overwritten. Executed schedules cannot be cancelled, and `run_due()`
  skips cancelled schedules entirely.
* **Deterministic tests** — time and ids are injected, so the test suite
  never depends on wall-clock time.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

CI runs the same commands on every push and pull request
(`.github/workflows/ci.yml`).
