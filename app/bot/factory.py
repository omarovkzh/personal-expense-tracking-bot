"""Builds the aiogram Dispatcher. No globals: dependencies are passed in."""

import logging

from aiogram import Dispatcher
from aiogram.types import ErrorEvent
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.handlers import build_router
from app.bot.middlewares import DbSessionMiddleware, LoggingMiddleware, UserMiddleware
from app.bot.texts import t
from app.core.config import Settings
from app.services.expense_service import resolve_language

logger = logging.getLogger(__name__)


def create_dispatcher(
    settings: Settings, session_factory: async_sessionmaker[AsyncSession]
) -> Dispatcher:
    """Wire middlewares (outermost first) and routers."""
    dp = Dispatcher()
    dp.update.outer_middleware(LoggingMiddleware())
    dp.update.outer_middleware(DbSessionMiddleware(session_factory))
    dp.update.outer_middleware(UserMiddleware(settings))
    dp.include_router(build_router())

    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        """Last line of defence: log the traceback, tell the user something broke."""
        logger.error("unhandled error", exc_info=event.exception)
        message = event.update.message or (
            event.update.callback_query.message if event.update.callback_query else None
        )
        from_user = event.update.message.from_user if event.update.message else None
        if message is not None and hasattr(message, "answer"):
            language = resolve_language(
                from_user.language_code if from_user else None, settings.default_language
            )
            await message.answer(t(language, "error_generic"))  # type: ignore[union-attr]
        return True

    return dp
