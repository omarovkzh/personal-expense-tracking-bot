from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Expense
from app.db.repositories import CategoryRepository, ExpenseRepository, UserRepository
from app.services.categories import DEFAULT_CATEGORIES

NOW = datetime(2026, 3, 15, 12, 0, tzinfo=UTC)


async def add_expense(
    session: AsyncSession,
    *,
    user_id: int = 1,
    slug: str = "food",
    amount: int = 150_000,
    created_at: datetime = NOW,
    note: str | None = None,
) -> Expense:
    category = await CategoryRepository(session).get_by_slug(slug)
    assert category is not None
    return await ExpenseRepository(session).add(
        user_id=user_id,
        category_id=category.id,
        amount_minor=amount,
        currency="KZT",
        note=note,
        created_at=created_at,
    )


async def test_seed_defaults_is_idempotent(session: AsyncSession) -> None:
    repo = CategoryRepository(session)
    await repo.seed_defaults()
    assert [c.slug for c in await repo.list_all()] == [c.slug for c in DEFAULT_CATEGORIES]


async def test_get_or_create_user_keeps_existing_settings(session: AsyncSession) -> None:
    user = await UserRepository(session).get_or_create(
        1, language="en", timezone="UTC", currency="USD"
    )
    assert (user.language, user.currency) == ("ru", "KZT")  # first values win


async def test_add_returns_expense_with_category_and_utc_datetime(session: AsyncSession) -> None:
    expense = await add_expense(session, note="latte")
    assert expense.id is not None
    assert expense.category.slug == "food"
    assert expense.created_at == NOW
    assert expense.created_at.tzinfo is not None


async def test_naive_datetime_is_rejected(session: AsyncSession) -> None:
    with pytest.raises(StatementError, match="Naive datetime"):
        await add_expense(session, created_at=datetime(2026, 1, 1))


async def test_non_positive_amount_violates_check_constraint(session: AsyncSession) -> None:
    with pytest.raises(IntegrityError):
        await add_expense(session, amount=0)


async def test_foreign_keys_are_enforced(session: AsyncSession) -> None:
    with pytest.raises(IntegrityError):
        await add_expense(session, user_id=999)


async def test_last_returns_newest_first_and_respects_limit(session: AsyncSession) -> None:
    for i in range(12):
        await add_expense(session, created_at=NOW + timedelta(minutes=i), note=f"n{i}")
    await add_expense(session, user_id=2, note="someone else")

    last = await ExpenseRepository(session).last(1, limit=10)

    assert [e.note for e in last] == [f"n{i}" for i in range(11, 1, -1)]


async def test_delete_only_own_expense(session: AsyncSession) -> None:
    expense = await add_expense(session, user_id=1)
    repo = ExpenseRepository(session)

    assert await repo.delete(2, expense.id) is False  # another user can't delete it
    assert await repo.delete(1, expense.id) is True
    assert await repo.delete(1, expense.id) is False  # already gone


async def test_set_category_changes_category_and_checks_owner(session: AsyncSession) -> None:
    expense = await add_expense(session, slug="other")
    transport = await CategoryRepository(session).get_by_slug("transport")
    assert transport is not None
    repo = ExpenseRepository(session)

    assert await repo.set_category(2, expense.id, transport.id) is None
    updated = await repo.set_category(1, expense.id, transport.id)

    assert updated is not None
    assert updated.category.slug == "transport"


async def test_totals_by_category_filters_period_and_user(session: AsyncSession) -> None:
    await add_expense(session, slug="food", amount=100_00)
    await add_expense(session, slug="food", amount=50_00)
    await add_expense(session, slug="transport", amount=300_00)
    await add_expense(session, slug="health", amount=999_00, created_at=NOW - timedelta(days=40))
    await add_expense(session, slug="food", amount=777_00, user_id=2)

    totals = await ExpenseRepository(session).totals_by_category(
        1, start=NOW - timedelta(days=1), end=NOW + timedelta(days=1)
    )

    assert [(t.slug, t.total_minor, t.count) for t in totals] == [
        ("transport", 300_00, 1),
        ("food", 150_00, 2),
    ]


async def test_totals_end_is_exclusive(session: AsyncSession) -> None:
    await add_expense(session, created_at=NOW)
    repo = ExpenseRepository(session)

    assert await repo.totals_by_category(1, NOW - timedelta(hours=1), NOW) == []
    assert len(await repo.totals_by_category(1, NOW, NOW + timedelta(hours=1))) == 1


async def test_list_all_oldest_first(session: AsyncSession) -> None:
    await add_expense(session, created_at=NOW, note="new")
    await add_expense(session, created_at=NOW - timedelta(days=1), note="old")

    assert [e.note for e in await ExpenseRepository(session).list_all(1)] == ["old", "new"]
