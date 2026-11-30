import csv
import io
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Expense
from app.db.repositories import CategoryRepository, ExpenseRepository
from app.services.export import HEADER, expenses_to_csv


async def make_expense(session: AsyncSession, note: str | None) -> Expense:
    category = await CategoryRepository(session).get_by_slug("food")
    assert category is not None
    return await ExpenseRepository(session).add(
        user_id=1,
        category_id=category.id,
        amount_minor=150_050,
        currency="KZT",
        note=note,
        created_at=datetime(2026, 3, 15, 20, 0, tzinfo=UTC),
    )


def parse(data: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))


async def test_csv_content_and_local_time(session: AsyncSession) -> None:
    expense = await make_expense(session, "кофе, с молоком")

    data = expenses_to_csv([expense], ZoneInfo("Asia/Almaty"))

    assert data.startswith(b"\xef\xbb\xbf")  # BOM for Excel
    rows = parse(data)
    assert tuple(rows[0]) == HEADER
    assert rows[1] == [
        str(expense.id),
        "2026-03-16 01:00",
        "1500.50",
        "KZT",
        "food",
        "кофе, с молоком",
    ]


async def test_csv_neutralises_formula_injection(session: AsyncSession) -> None:
    expense = await make_expense(session, '=HYPERLINK("http://evil")')

    rows = parse(expenses_to_csv([expense], ZoneInfo("UTC")))

    assert rows[1][-1].startswith("'=")


def test_empty_export_has_only_header() -> None:
    assert len(parse(expenses_to_csv([], ZoneInfo("UTC")))) == 1
