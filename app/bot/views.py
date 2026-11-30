"""Pure text rendering of domain objects (no aiogram calls), so it is easy to test."""

from html import escape

from app.bot.texts import t
from app.db.models import Expense
from app.services.categories import CATEGORIES_BY_SLUG
from app.services.money import format_money


def category_label(language: str, slug: str) -> tuple[str, str]:
    """(emoji, translated name) for a category slug; unknown slugs degrade gracefully."""
    category = CATEGORIES_BY_SLUG.get(slug)
    return (category.emoji, category.name(language)) if category else ("📦", slug)


def render_saved(language: str, expense: Expense) -> str:
    """The confirmation shown after saving (or re-categorising) an expense."""
    emoji, name = category_label(language, expense.category.slug)
    note = f" · {escape(expense.note)}" if expense.note else ""
    return t(
        language,
        "saved",
        amount=format_money(expense.amount_minor, expense.currency),
        emoji=emoji,
        category=name,
        note=note,
    )
