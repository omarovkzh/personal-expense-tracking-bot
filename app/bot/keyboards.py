"""Inline keyboards and their typed callback data."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.bot.texts import t
from app.services.categories import DEFAULT_CATEGORIES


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
