"""Errors raised by :mod:`report_scheduler`."""

from __future__ import annotations


class SchedulerError(Exception):
    """Base class for every error raised by the scheduler."""


class ValidationError(SchedulerError, ValueError):
    """Raised when caller supplied input is malformed."""


class ScheduleNotFoundError(SchedulerError, LookupError):
    """Raised when a schedule id does not exist."""


class ScheduleAlreadyExecutedError(SchedulerError):
    """Raised when an operation is not allowed on an executed schedule."""
