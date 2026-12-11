from __future__ import annotations

from datetime import datetime, timezone

import pytest

from report_scheduler import ValidationError, cron_matches, validate_cron, validate_email, validate_report_id


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Sales@Example.COM", "sales@example.com"),
        ("  ops@example.org  ", "ops@example.org"),
    ],
)
def test_validate_email_normalises(raw: str, expected: str) -> None:
    assert validate_email(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["", "no-at-sign", "a@b", "@example.com", "two@@example.com", "a b@example.com", 42],
)
def test_validate_email_rejects_invalid(raw: object) -> None:
    with pytest.raises(ValidationError):
        validate_email(raw)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("*/15 * * * *", "*/15 * * * *"),
        ("  0   9  *  *  1 ", "0 9 * * 1"),
    ],
)
def test_validate_cron_normalises(raw: str, expected: str) -> None:
    assert validate_cron(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "* * * *",
        "* * * * * *",
        "60 * * * *",
        "*/0 * * * *",
        "* 24 * * *",
        "* * 0 * *",
        "*/15 * * JAN *",
        "1-5 * * * *",
    ],
)
def test_validate_cron_rejects_invalid(raw: str) -> None:
    with pytest.raises(ValidationError):
        validate_cron(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("monthly-sales", "monthly-sales"),
        ("  r_2026.01  ", None),
    ],
)
def test_validate_report_id(raw: str, expected: str | None) -> None:
    if expected is None:
        with pytest.raises(ValidationError):
            validate_report_id(raw)
    else:
        assert validate_report_id(raw) == expected


def test_cron_matches_minute_granularity() -> None:
    moment = datetime(2026, 1, 5, 9, 15, 42, tzinfo=timezone.utc)  # Monday
    assert cron_matches("*/15 * * * *", moment)
    assert not cron_matches("*/15 * * * *", moment.replace(minute=16))


def test_cron_matches_weekday_uses_sunday_as_zero() -> None:
    sunday = datetime(2026, 1, 4, 9, 0, tzinfo=timezone.utc)
    monday = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert sunday.weekday() == 6
    assert cron_matches("0 9 * * 0", sunday)
    assert not cron_matches("0 9 * * 0", monday)
    assert cron_matches("0 9 * * 1", monday)


def test_cron_matches_day_and_month() -> None:
    moment = datetime(2026, 3, 1, 0, 0, tzinfo=timezone.utc)
    assert cron_matches("0 0 1 3 *", moment)
    assert not cron_matches("0 0 2 3 *", moment)
    assert not cron_matches("0 0 1 4 *", moment)
