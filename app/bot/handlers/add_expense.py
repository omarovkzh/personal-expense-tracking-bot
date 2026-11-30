"""Free-form messages ("кофе 1500") and the inline buttons shown after saving."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards import CategoryCb, ExpenseCb, categories_keyboard, confirm_keyboard
from app.bot.texts import t
from app.bot.views import render_saved
from app.db.models import User
from app.services.expense_service import ExpenseService
from app.services.parser import ParseError


async def on_expense_text(message: Message, user: User, service: ExpenseService) -> None:
    """Parse the message; save it and offer category buttons, or explain what's wrong."""
    try:
        expense = await service.add_from_text(user, message.text or "")
    except ParseError as error:
        await message.answer(t(user.language, f"err_{error.code.value}"))
        return
    await message.answer(
        render_saved(user.language, expense),
        reply_markup=confirm_keyboard(user.language, expense.id),
    )


async def on_unknown_command(message: Message, user: User) -> None:
    await message.answer(t(user.language, "unknown_command"))


async def on_non_text(message: Message, user: User) -> None:
    await message.answer(t(user.language, "err_empty"))


async def on_confirm(callback: CallbackQuery) -> None:
    """ "Correct": just drop the buttons."""
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_reply_markup(reply_markup=None)


async def on_pick_category(callback: CallbackQuery, callback_data: ExpenseCb, user: User) -> None:
    """ "Change category": swap the buttons for the category list."""
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_reply_markup(
            reply_markup=categories_keyboard(user.language, callback_data.expense_id)
        )


async def on_category_chosen(
    callback: CallbackQuery, callback_data: CategoryCb, user: User, service: ExpenseService
) -> None:
    expense = await service.change_category(user, callback_data.expense_id, callback_data.slug)
    if expense is None:
        await callback.answer(t(user.language, "expense_not_found"), show_alert=True)
        return
    await callback.answer(t(user.language, "category_changed"))
    if isinstance(callback.message, Message):
        await callback.message.edit_text(render_saved(user.language, expense), reply_markup=None)


def build_router() -> Router:
    router = Router(name="add_expense")
    router.callback_query.register(on_confirm, ExpenseCb.filter(F.action == "ok"))
    router.callback_query.register(on_pick_category, ExpenseCb.filter(F.action == "pick"))
    router.callback_query.register(on_category_chosen, CategoryCb.filter())
    return router


def build_fallback_router() -> Router:
    """Catch-all handlers; must be included *after* every command router."""
    router = Router(name="fallback")
    router.message.register(on_unknown_command, F.text.startswith("/"))
    router.message.register(on_expense_text, F.text)
    router.message.register(on_non_text)
    return router
