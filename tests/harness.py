"""Test harness: runs the real Dispatcher against a fake Telegram API (no network)."""

from datetime import UTC, datetime
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendDocument, SendMessage, TelegramMethod
from aiogram.types import Chat, Message


class FakeSession(BaseSession):
    """Records every API call instead of sending it."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[TelegramMethod[Any]] = []

    async def close(self) -> None:
        return None

    async def stream_content(self, *args: Any, **kwargs: Any):  # type: ignore[no-untyped-def]
        yield b""

    async def make_request(  # type: ignore[no-untyped-def]
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,  # noqa: ASYNC109 (signature fixed by BaseSession)
    ):
        self.calls.append(method)
        if isinstance(method, SendMessage | SendDocument):
            return Message(
                message_id=len(self.calls),
                date=datetime.now(UTC),
                chat=Chat(id=int(method.chat_id), type="private"),
                text=getattr(method, "text", None),
            )
        return True


class BotHarness:
    """Feeds fake updates to the dispatcher and exposes what the bot answered."""

    def __init__(self, dispatcher: Dispatcher) -> None:
        self.dispatcher = dispatcher
        self.session = FakeSession()
        self.bot = Bot(token="123:fake", session=self.session)
        self._update_id = 0

    @staticmethod
    def _user(user_id: int, lang: str) -> dict[str, Any]:
        return {"id": user_id, "is_bot": False, "first_name": "Test", "language_code": lang}

    def _next(self) -> int:
        self._update_id += 1
        return self._update_id

    async def send(self, text: str, *, user_id: int = 1, lang: str = "ru") -> None:
        message: dict[str, Any] = {
            "message_id": self._next(),
            "date": int(datetime.now(UTC).timestamp()),
            "chat": {"id": user_id, "type": "private"},
            "from": self._user(user_id, lang),
            "text": text,
        }
        if text.startswith("/"):
            command = text.split()[0]
            message["entities"] = [{"type": "bot_command", "offset": 0, "length": len(command)}]
        await self.dispatcher.feed_raw_update(
            self.bot, {"update_id": self._next(), "message": message}
        )

    async def press(
        self, data: str, *, user_id: int = 1, lang: str = "ru", message_id: int = 100
    ) -> None:
        callback = {
            "id": str(self._next()),
            "from": self._user(user_id, lang),
            "chat_instance": "test",
            "data": data,
            "message": {
                "message_id": message_id,
                "date": int(datetime.now(UTC).timestamp()),
                "chat": {"id": user_id, "type": "private"},
                "text": "previous bot message",
            },
        }
        await self.dispatcher.feed_raw_update(
            self.bot, {"update_id": self._next(), "callback_query": callback}
        )

    def calls_of(self, method_type: type[TelegramMethod[Any]]) -> list[Any]:
        return [c for c in self.session.calls if isinstance(c, method_type)]

    @property
    def answers(self) -> list[str]:
        """Texts of all messages the bot sent, oldest first."""
        return [c.text for c in self.calls_of(SendMessage)]

    @property
    def last_answer(self) -> str:
        return self.answers[-1]
