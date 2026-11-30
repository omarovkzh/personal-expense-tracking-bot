"""Use-cases of the bot. Orchestrates parser, categorizer and repositories.

Knows nothing about Telegram: input is plain text/ids, output is domain objects.
Doesn't commit; the caller (middleware) owns the transaction.
"""

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import SUPPORTED_LANGUAGES, Settings
from app.db.models import Expense, User
from app.db.repositories import CategoryRepository, ExpenseRepository, UserRepository
from app.db.types import utcnow
from app.services.categories import OTHER_SLUG
from app.services.categorizer import KeywordCategorizer
from app.services.export import expenses_to_csv
from app.services.parser import parse_expense
from app.services.stats import Period, Report, build_report, period_bounds


def resolve_language(language_code: str | None, default: str) -> str:
    """Pick a supported UI language from Telegram's ``language_code`` (e.g. "en-US")."""
    short = (language_code or "").lower()[:2]
    return short if short in SUPPORTED_LANGUAGES else default


class ExpenseService:
    """Everything the bot can do with a user's expenses."""

    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        categorizer: KeywordCategorizer | None = None,
    ) -> None:
        self._settings = settings
        self._categorizer = categorizer or KeywordCategorizer()
        self._users = UserRepository(session)
        self._categories = CategoryRepository(session)
        self._expenses = ExpenseRepository(session)

    async def register_user(self, user_id: int, language_code: str | None) -> User:
        """Get the user, creating them on first contact with sensible defaults."""
        return await self._users.get_or_create(
            user_id,
            language=resolve_language(language_code, self._settings.default_language),
            timezone=self._settings.default_timezone,
            currency=self._settings.default_currency,
        )

    async def set_language(self, user: User, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {language}")
        user.language = language

    async def add_from_text(self, user: User, text: str) -> Expense:
        """Parse a free-form message and save it. Raises ``ParseError`` on bad input."""
        parsed = parse_expense(text, max_amount=self._settings.max_amount)
        slug = parsed.category_slug or self._categorizer.categorize(parsed.note)
        category = await self._categories.get_by_slug(slug) or await self._categories.get_by_slug(
            OTHER_SLUG
        )
        if category is None:  # migrations seed it, so this means a broken database
            raise RuntimeError("Default categories are missing; run `alembic upgrade head`")
        return await self._expenses.add(
            user_id=user.id,
            category_id=category.id,
            amount_minor=parsed.amount_minor,
            currency=user.currency,
            note=parsed.note,
        )

    async def change_category(self, user: User, expense_id: int, slug: str) -> Expense | None:
        """Re-categorise an expense; ``None`` if it or the category doesn't exist."""
        category = await self._categories.get_by_slug(slug)
        if category is None:
            return None
        return await self._expenses.set_category(user.id, expense_id, category.id)

    async def delete(self, user: User, expense_id: int) -> bool:
        return await self._expenses.delete(user.id, expense_id)

    async def last(self, user: User, limit: int = 10) -> Sequence[Expense]:
        return await self._expenses.last(user.id, limit)

    async def report(self, user: User, period: Period, now: datetime | None = None) -> Report:
        start, end = period_bounds(period, now or utcnow(), ZoneInfo(user.timezone))
        return build_report(await self._expenses.totals_by_category(user.id, start, end))

    async def export_csv(self, user: User) -> tuple[bytes, int]:
        """CSV bytes of all the user's expenses and how many rows they contain."""
        expenses = await self._expenses.list_all(user.id)
        return expenses_to_csv(expenses, ZoneInfo(user.timezone)), len(expenses)
