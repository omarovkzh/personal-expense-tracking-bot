"""The "/" command menu shown in Telegram, localised per interface language."""

from aiogram import Bot
from aiogram.types import BotCommand

_COMMANDS: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("today", "Spending today"),
        ("week", "Spending this week"),
        ("month", "Spending this month"),
        ("last", "Last 10 expenses"),
        ("categories", "List of categories"),
        ("export", "Export to CSV"),
        ("language", "Interface language"),
        ("help", "How to use the bot"),
    ],
    "ru": [
        ("today", "Расходы за сегодня"),
        ("week", "Расходы за неделю"),
        ("month", "Расходы за месяц"),
        ("last", "Последние 10 расходов"),
        ("categories", "Список категорий"),
        ("export", "Выгрузка в CSV"),
        ("language", "Язык интерфейса"),
        ("help", "Как пользоваться"),
    ],
}


async def set_bot_commands(bot: Bot) -> None:
    """English is the default menu; Russian-language clients get the Russian one."""
    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in _COMMANDS["en"]])
    await bot.set_my_commands(
        [BotCommand(command=c, description=d) for c, d in _COMMANDS["ru"]], language_code="ru"
    )
