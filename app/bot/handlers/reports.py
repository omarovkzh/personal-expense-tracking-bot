"""/today, /week, /month."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.bot.views import render_report
from app.db.models import User
from app.services.expense_service import ExpenseService
from app.services.stats import Period


async def _send_report(
    message: Message, user: User, service: ExpenseService, period: Period
) -> None:
    report = await service.report(user, period)
    await message.answer(render_report(user.language, period, report, user.currency))


async def cmd_today(message: Message, user: User, service: ExpenseService) -> None:
    await _send_report(message, user, service, Period.TODAY)


async def cmd_week(message: Message, user: User, service: ExpenseService) -> None:
    await _send_report(message, user, service, Period.WEEK)


async def cmd_month(message: Message, user: User, service: ExpenseService) -> None:
    await _send_report(message, user, service, Period.MONTH)


def build_router() -> Router:
    router = Router(name="reports")
    router.message.register(cmd_today, Command("today"))
    router.message.register(cmd_week, Command("week"))
    router.message.register(cmd_month, Command("month"))
    return router
