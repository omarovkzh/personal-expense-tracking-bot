"""Inline keyboards and their typed callback data."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


class LanguageCb(CallbackData, prefix="lang"):
    """User picked an interface language."""

    code: str


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🇷🇺 Русский", callback_data=LanguageCb(code="ru"))
    builder.button(text="🇬🇧 English", callback_data=LanguageCb(code="en"))
    return builder.as_markup()
