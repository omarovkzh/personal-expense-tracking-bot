"""/last (with per-item delete buttons) and /export."""

from zoneinfo import ZoneInfo

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message

from app.bot.keyboards import DeleteCb, last_keyboard
from app.bot.texts import t
from app.bot.views import render_last
from app.db.models import User
from app.db.types import utcnow
from app.services.expense_service import ExpenseService

LAST_LIMIT = 10


async def _render(user: User, service: ExpenseService) -> tuple[str, InlineKeyboardMarkup | None]:
    """Current list text and keyboard (``None`` markup when the list is empty)."""
    expenses = await service.last(user, LAST_LIMIT)
    text = render_last(user.language, expenses, ZoneInfo(user.timezone))
    return text, (last_keyboard(expenses) if expenses else None)


async def cmd_last(message: Message, user: User, service: ExpenseService) -> None:
    text, keyboard = await _render(user, service)
    await message.answer(text, reply_markup=keyboard)


async def on_delete(
    callback: CallbackQuery, callback_data: DeleteCb, user: User, service: ExpenseService
) -> None:
    """Delete one expense and refresh the list in place."""
    if not await service.delete(user, callback_data.expense_id):
        await callback.answer(t(user.language, "expense_not_found"), show_alert=True)
    else:
        await callback.answer(t(user.language, "deleted"))
    if isinstance(callback.message, Message):
        text, keyboard = await _render(user, service)
        await callback.message.edit_text(text, reply_markup=keyboard)


async def cmd_export(message: Message, user: User, service: ExpenseService) -> None:
    data, count = await service.export_csv(user)
    if count == 0:
        await message.answer(t(user.language, "export_empty"))
        return
    filename = f"expenses_{utcnow():%Y-%m-%d}.csv"
    await message.answer_document(
        BufferedInputFile(data, filename=filename),
        caption=t(user.language, "export_caption", count=count),
    )


def build_router() -> Router:
    router = Router(name="history")
    router.message.register(cmd_last, Command("last"))
    router.message.register(cmd_export, Command("export"))
    router.callback_query.register(on_delete, DeleteCb.filter())
    return router
