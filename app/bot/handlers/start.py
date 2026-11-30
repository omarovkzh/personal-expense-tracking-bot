"""/start, /help, /categories, /language."""

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards import LanguageCb, language_keyboard
from app.bot.texts import t
from app.db.models import User
from app.services.categories import DEFAULT_CATEGORIES
from app.services.expense_service import ExpenseService


async def cmd_start(message: Message, user: User) -> None:
    await message.answer(t(user.language, "start"))


async def cmd_categories(message: Message, user: User) -> None:
    items = "\n".join(f"{c.emoji} {c.name(user.language)}" for c in DEFAULT_CATEGORIES)
    await message.answer(t(user.language, "categories_title", items=items))


async def cmd_language(message: Message, user: User) -> None:
    await message.answer(t(user.language, "language_prompt"), reply_markup=language_keyboard())


async def on_language_chosen(
    callback: CallbackQuery, callback_data: LanguageCb, user: User, service: ExpenseService
) -> None:
    await service.set_language(user, callback_data.code)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(t(user.language, "language_changed"))


def build_router() -> Router:
    """Fresh router per dispatcher (an aiogram Router can only be attached once)."""
    router = Router(name="start")
    router.message.register(cmd_start, CommandStart())
    router.message.register(cmd_start, Command("help"))
    router.message.register(cmd_categories, Command("categories"))
    router.message.register(cmd_language, Command("language"))
    router.callback_query.register(on_language_chosen, LanguageCb.filter())
    return router
