"""Middlewares: request logging, per-update DB transaction, access control + user context."""

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.texts import t
from app.core.config import Settings
from app.services.expense_service import ExpenseService, resolve_language

logger = logging.getLogger(__name__)

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class LoggingMiddleware(BaseMiddleware):
    """One structured log line per update with who/what/how long."""

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        started = time.perf_counter()
        try:
            return await handler(event, data)
        finally:
            tg_user = data.get("event_from_user")
            logger.info(
                "update handled",
                extra={
                    "update_id": getattr(event, "update_id", None),
                    "event_type": getattr(event, "event_type", None),
                    "user_id": tg_user.id if tg_user else None,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )


class DbSessionMiddleware(BaseMiddleware):
    """One DB session and transaction per update: commit on success, roll back on error."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        async with self._session_factory() as session, session.begin():
            data["session"] = session
            return await handler(event, data)


class UserMiddleware(BaseMiddleware):
    """Enforce the optional user whitelist, then load/create the user and build the service."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot or not isinstance(event, Update):
            return None

        allowed = self._settings.allowed_user_ids
        if allowed and tg_user.id not in allowed:
            logger.warning("access denied", extra={"user_id": tg_user.id})
            text = t(
                resolve_language(tg_user.language_code, self._settings.default_language),
                "access_denied",
            )
            if event.message:
                await event.message.answer(text)
            elif event.callback_query:
                await event.callback_query.answer(text, show_alert=True)
            return None

        service = ExpenseService(data["session"], self._settings)
        user = await service.register_user(tg_user.id, tg_user.language_code)
        data.update(service=service, user=user)
        return await handler(event, data)
