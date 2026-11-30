"""CSV export."""

import csv
import io
from collections.abc import Sequence
from zoneinfo import ZoneInfo

from app.db.models import Expense

HEADER = ("id", "date", "amount", "currency", "category", "note")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: str) -> str:
    """Neutralise spreadsheet formula injection ("=HYPERLINK(...)") in user-supplied text."""
    return f"'{value}" if value.startswith(_FORMULA_PREFIXES) else value


def expenses_to_csv(expenses: Sequence[Expense], tz: ZoneInfo) -> bytes:
    """Serialise expenses to UTF-8 CSV (with BOM so Excel detects the encoding).

    The category is exported as its stable slug, not a translated name, so the file
    stays machine-friendly regardless of the user's interface language.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(HEADER)
    for expense in expenses:
        major, minor = divmod(expense.amount_minor, 100)
        writer.writerow(
            (
                expense.id,
                expense.created_at.astimezone(tz).strftime("%Y-%m-%d %H:%M"),
                f"{major}.{minor:02d}",
                expense.currency,
                expense.category.slug,
                _safe_cell(expense.note or ""),
            )
        )
    return buffer.getvalue().encode("utf-8-sig")
