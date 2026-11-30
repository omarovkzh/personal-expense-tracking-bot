from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from app.db.repositories import CategoryTotal
from app.services.stats import Period, build_report, period_bounds

ALMATY = ZoneInfo("Asia/Almaty")  # UTC+5


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=UTC)


def test_today_follows_the_users_midnight_not_utc() -> None:
    # 23:30 UTC on the 15th is already 04:30 on the 16th in Almaty.
    start, end = period_bounds(Period.TODAY, utc(2026, 3, 15, 23, 30), ALMATY)
    assert (start, end) == (utc(2026, 3, 15, 19), utc(2026, 3, 16, 19))


def test_week_starts_on_monday() -> None:
    # 2026-03-15 is a Sunday -> the week began Monday 2026-03-09 (local midnight).
    start, end = period_bounds(Period.WEEK, utc(2026, 3, 15, 12), ALMATY)
    assert (start, end) == (utc(2026, 3, 8, 19), utc(2026, 3, 15, 19))


@pytest.mark.parametrize(
    ("now", "start", "end"),
    [
        (utc(2026, 3, 15, 12), utc(2026, 2, 28, 19), utc(2026, 3, 31, 19)),
        (utc(2026, 12, 31, 12), utc(2026, 11, 30, 19), utc(2026, 12, 31, 19)),  # year rollover
    ],
)
def test_month_bounds(now: datetime, start: datetime, end: datetime) -> None:
    assert period_bounds(Period.MONTH, now, ALMATY) == (start, end)


def test_build_report_sorts_and_computes_percentages() -> None:
    report = build_report([CategoryTotal("food", 25_00, 2), CategoryTotal("transport", 75_00, 1)])

    assert report.total_minor == 100_00
    assert report.count == 3
    assert [(c.slug, c.percent) for c in report.categories] == [("transport", 75), ("food", 25)]


def test_build_report_empty() -> None:
    report = build_report([])
    assert (report.total_minor, report.count, report.categories) == (0, 0, ())
