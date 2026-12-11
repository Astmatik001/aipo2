"""Input validation helpers.

Every public helper either returns a normalised value or raises
:class:`report_scheduler.errors.ValidationError`.
"""

from __future__ import annotations

import re
from datetime import datetime

from .errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_REPORT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_CRON_FIELD_RE = re.compile(r"^(\*|\d{1,2})(/\d{1,2})?$")

# Inclusive (low, high) bounds for minute, hour, day-of-month, month, dow.
_CRON_BOUNDS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 6))

MAX_REASON_LENGTH = 500


def validate_report_id(value: str) -> str:
    """Validate a report identifier such as ``monthly-sales``."""
    if not isinstance(value, str):
        raise ValidationError("report_id must be a string")
    candidate = value.strip()
    if not _REPORT_ID_RE.match(candidate):
        raise ValidationError(f"invalid report_id: {value!r}")
    return candidate


def validate_email(value: str) -> str:
    """Validate and normalise a recipient e-mail address."""
    if not isinstance(value, str):
        raise ValidationError("recipient must be a string")
    candidate = value.strip()
    if not _EMAIL_RE.match(candidate):
        raise ValidationError(f"invalid e-mail address: {value!r}")
    return candidate.lower()


def _parse_field(field: str, bounds: tuple[int, int]) -> list[int]:
    low, high = bounds
    match = _CRON_FIELD_RE.match(field)
    if match is None:
        raise ValidationError(f"unsupported cron field: {field!r}")

    base, _, step = field.partition("/")
    step_value = int(step) if step else 1
    if step_value < 1:
        raise ValidationError(f"cron step must be positive: {field!r}")

    if base == "*":
        return list(range(low, high + 1, step_value))

    start = int(base)
    if not low <= start <= high:
        raise ValidationError(
            f"cron value {start} out of range {low}-{high}: {field!r}"
        )
    return [start]


def validate_cron(expr: str) -> str:
    """Validate a five-field cron expression and return it normalised.

    Supported syntax is deliberately small: ``*``, a plain integer and
    ``*/N`` steps.  Month and weekday names are not supported.
    """
    if not isinstance(expr, str):
        raise ValidationError("cron expression must be a string")
    fields = expr.split()
    if len(fields) != 5:
        raise ValidationError("cron expression must have exactly 5 fields")
    for field, bounds in zip(fields, _CRON_BOUNDS):
        _parse_field(field, bounds)
    return " ".join(fields)


def cron_matches(expr: str, moment: datetime) -> bool:
    """Return ``True`` if the five-field cron expression matches ``moment``.

    Matching is done at minute granularity.  For day-of-month and
    day-of-week the simple "both must match" rule is used.
    """
    validate_cron(expr)
    minute, hour, day, month, weekday = expr.split()
    cron_weekday = (moment.weekday() + 1) % 7  # cron: Sunday == 0
    checks = (
        (minute, moment.minute, 0),
        (hour, moment.hour, 1),
        (day, moment.day, 2),
        (month, moment.month, 3),
        (weekday, cron_weekday, 4),
    )
    for field, value, index in checks:
        if value not in _parse_field(field, _CRON_BOUNDS[index]):
            return False
    return True


def validate_reason(value: str | None) -> str | None:
    """Validate an optional cancellation reason and return it normalised.

    ``None`` and blank strings are normalised to ``None`` so the stored
    value is unambiguous.  Leading and trailing whitespace is trimmed;
    inner whitespace (including newlines) is preserved.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError("reason must be a string")
    candidate = value.strip()
    if not candidate:
        return None
    if len(candidate) > MAX_REASON_LENGTH:
        raise ValidationError(
            f"reason is longer than {MAX_REASON_LENGTH} characters"
        )
    return candidate
