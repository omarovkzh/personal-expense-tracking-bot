"""Inline keyboards and their typed callback data."""

from collections.abc import Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.bot.texts import t
from app.db.models import Expense
from app.services.categories import DEFAULT_CATEGORIES
from app.services.money import format_money


class LanguageCb(CallbackData, prefix="lang"):
    """User picked an interface language."""

    code: str


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🇷🇺 Русский", callback_data=LanguageCb(code="ru"))
    builder.button(text="🇬🇧 English", callback_data=LanguageCb(code="en"))
    return builder.as_markup()


class ExpenseCb(CallbackData, prefix="exp"):
    """Action on a saved expense: ``ok`` (confirm) or ``pick`` (open category list)."""

    action: str
    expense_id: int


class CategoryCb(CallbackData, prefix="cat"):
    """User chose a category for an expense."""

    expense_id: int
    slug: str


def confirm_keyboard(language: str, expense_id: int) -> InlineKeyboardMarkup:
    """Shown under a freshly saved expense."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text=t(language, "btn_ok"), callback_data=ExpenseCb(action="ok", expense_id=expense_id)
    )
    builder.button(
        text=t(language, "btn_change"),
        callback_data=ExpenseCb(action="pick", expense_id=expense_id),
    )
    builder.adjust(2)
    return builder.as_markup()


def categories_keyboard(language: str, expense_id: int) -> InlineKeyboardMarkup:
    """All categories, two per row."""
    builder = InlineKeyboardBuilder()
    for category in DEFAULT_CATEGORIES:
        builder.button(
            text=f"{category.emoji} {category.name(language)}",
            callback_data=CategoryCb(expense_id=expense_id, slug=category.slug),
        )
    builder.adjust(2)
    return builder.as_markup()


class DeleteCb(CallbackData, prefix="del"):
    """User asked to delete an expense from the /last list."""

    expense_id: int


def last_keyboard(expenses: Sequence[Expense]) -> InlineKeyboardMarkup:
    """One delete button per listed expense, numbered like the list text."""
    builder = InlineKeyboardBuilder()
    for number, expense in enumerate(expenses, start=1):
        label = f"🗑 {number}. {format_money(expense.amount_minor, expense.currency)}"
        if expense.note:
            label += f" {expense.note[:20]}"
        builder.button(text=label, callback_data=DeleteCb(expense_id=expense.id))
    builder.adjust(1)
    return builder.as_markup()
