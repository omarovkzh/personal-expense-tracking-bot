"""Data-access layer. Repositories flush but never commit: the caller owns the transaction."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Category, Expense, User
from app.db.types import utcnow
from app.services.categories import DEFAULT_CATEGORIES


@dataclass(frozen=True, slots=True)
class CategoryTotal:
    """Aggregated spending for one category."""

    slug: str
    total_minor: int
    count: int


class UserRepository:
    """Users, keyed by Telegram id."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def get_or_create(
        self, user_id: int, *, language: str, timezone: str, currency: str
    ) -> User:
        """Return the user, creating it with the given defaults on first contact."""
        user = await self.get(user_id)
        if user is None:
            user = User(id=user_id, language=language, timezone=timezone, currency=currency)
            self._session.add(user)
            await self._session.flush()
        return user


class CategoryRepository:
    """Categories (a small, mostly static table)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> Sequence[Category]:
        result = await self._session.scalars(select(Category).order_by(Category.id))
        return result.all()

    async def get_by_slug(self, slug: str) -> Category | None:
        return await self._session.scalar(select(Category).where(Category.slug == slug))

    async def seed_defaults(self) -> None:
        """Insert missing default categories. Idempotent."""
        existing = {c.slug for c in await self.list_all()}
        self._session.add_all(
            Category(slug=c.slug) for c in DEFAULT_CATEGORIES if c.slug not in existing
        )
        await self._session.flush()


class ExpenseRepository:
    """Expenses. Every query is scoped by ``user_id`` so users can never touch each other's data."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(
        self,
        *,
        user_id: int,
        category_id: int,
        amount_minor: int,
        currency: str,
        note: str | None = None,
        created_at: datetime | None = None,
    ) -> Expense:
        expense = Expense(
            user_id=user_id,
            category_id=category_id,
            amount_minor=amount_minor,
            currency=currency,
            note=note,
            created_at=created_at or utcnow(),
        )
        self._session.add(expense)
        await self._session.flush()
        await self._session.refresh(expense, attribute_names=["category"])
        return expense

    async def get(self, user_id: int, expense_id: int) -> Expense | None:
        return await self._session.scalar(
            select(Expense).where(Expense.id == expense_id, Expense.user_id == user_id)
        )

    async def delete(self, user_id: int, expense_id: int) -> bool:
        """Delete one expense; ``False`` if it doesn't exist or belongs to someone else."""
        result = await self._session.execute(
            delete(Expense).where(Expense.id == expense_id, Expense.user_id == user_id)
        )
        return result.rowcount > 0

    async def set_category(self, user_id: int, expense_id: int, category_id: int) -> Expense | None:
        """Change an expense's category; ``None`` if it isn't found for this user."""
        expense = await self.get(user_id, expense_id)
        if expense is None:
            return None
        expense.category_id = category_id
        await self._session.flush()
        await self._session.refresh(expense, attribute_names=["category"])
        return expense

    async def last(self, user_id: int, limit: int = 10) -> Sequence[Expense]:
        """Most recent expenses first."""
        result = await self._session.scalars(
            select(Expense)
            .where(Expense.user_id == user_id)
            .order_by(Expense.created_at.desc(), Expense.id.desc())
            .limit(limit)
        )
        return result.all()

    async def list_all(self, user_id: int) -> Sequence[Expense]:
        """Every expense, oldest first (used for CSV export)."""
        result = await self._session.scalars(
            select(Expense)
            .where(Expense.user_id == user_id)
            .order_by(Expense.created_at, Expense.id)
        )
        return result.all()

    async def totals_by_category(
        self, user_id: int, start: datetime, end: datetime
    ) -> list[CategoryTotal]:
        """Sum and count per category for ``start <= created_at < end``, biggest first."""
        total = func.sum(Expense.amount_minor)
        rows = await self._session.execute(
            select(Category.slug, total, func.count(Expense.id))
            .join(Category, Category.id == Expense.category_id)
            .where(
                Expense.user_id == user_id,
                Expense.created_at >= start,
                Expense.created_at < end,
            )
            .group_by(Category.slug)
            .order_by(total.desc(), Category.slug)
        )
        return [CategoryTotal(slug, int(amount), count) for slug, amount, count in rows]
