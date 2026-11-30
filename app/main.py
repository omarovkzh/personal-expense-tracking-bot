"""Entry point: ``python -m app.main``. This is the composition root."""

import asyncio
import logging

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.commands import set_bot_commands
from app.bot.factory import create_dispatcher
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.session import create_engine, create_session_factory

logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level, json_output=settings.log_json)

    engine = create_engine(settings.database_url)
    dispatcher = create_dispatcher(settings, create_session_factory(engine))
    bot = Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    logger.info("starting bot", extra={"database": engine.url.render_as_string()})
    try:
        await set_bot_commands(bot)
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
