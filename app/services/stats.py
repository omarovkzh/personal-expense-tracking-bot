"""Reporting: calendar-period boundaries in the user's timezone and per-category summaries."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from app.db.repositories import CategoryTotal


class Period(StrEnum):
    """Report periods. ``week`` is the calendar week (Monday-based), not "last 7 days"."""

    TODAY = "today"
    WEEK = "week"
    MONTH = "month"


def period_bounds(period: Period, now: datetime, tz: ZoneInfo) -> tuple[datetime, datetime]:
    """Return ``[start, end)`` in UTC for the period containing ``now`` in the user's timezone.

    "Today" must follow the *user's* midnight, not UTC's, otherwise an evening
    expense in Almaty (UTC+5) lands on the wrong day.
    """
    today: date = now.astimezone(tz).date()
    if period is Period.TODAY:
        first, next_first = today, today + timedelta(days=1)
    elif period is Period.WEEK:
        first = today - timedelta(days=today.weekday())
        next_first = first + timedelta(days=7)
    else:
        first = today.replace(day=1)
        next_first = (first + timedelta(days=32)).replace(day=1)

    def to_utc(day: date) -> datetime:
        return datetime.combine(day, time.min, tzinfo=tz).astimezone(UTC)

    return to_utc(first), to_utc(next_first)


@dataclass(frozen=True, slots=True)
class CategoryShare:
    """One line of a report."""

    slug: str
    total_minor: int
    count: int
    percent: int


@dataclass(frozen=True, slots=True)
class Report:
    """Total spent and a per-category breakdown (largest first)."""

    total_minor: int
    count: int
    categories: tuple[CategoryShare, ...]


def build_report(totals: Sequence[CategoryTotal]) -> Report:
    """Turn raw per-category sums into a report with percentages."""
    grand_total = sum(t.total_minor for t in totals)
    shares = tuple(
        CategoryShare(
            slug=t.slug,
            total_minor=t.total_minor,
            count=t.count,
            percent=round(t.total_minor * 100 / grand_total),
        )
        for t in sorted(totals, key=lambda t: (-t.total_minor, t.slug))
    )
    return Report(total_minor=grand_total, count=sum(t.count for t in totals), categories=shares)
