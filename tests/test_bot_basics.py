from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.factory import create_dispatcher
from app.bot.keyboards import LanguageCb
from app.bot.texts import TEXTS, t
from app.core.config import Settings
from app.db.repositories import UserRepository
from tests.harness import BotHarness


def test_all_languages_define_the_same_keys() -> None:
    assert set(TEXTS["ru"]) == set(TEXTS["en"])


def test_translation_falls_back_to_english() -> None:
    assert t("de", "language_prompt") == TEXTS["en"]["language_prompt"]


def test_callback_data_roundtrip() -> None:
    assert LanguageCb.unpack(LanguageCb(code="en").pack()) == LanguageCb(code="en")


async def test_start_replies_in_telegram_language(harness: BotHarness) -> None:
    await harness.send("/start", lang="ru")
    await harness.send("/start", user_id=2, lang="en-US")

    assert "Привет" in harness.answers[0]
    assert "Hi!" in harness.answers[1]


async def test_categories_are_listed_in_user_language(harness: BotHarness) -> None:
    await harness.send("/categories", lang="en")

    assert "🍔 Food" in harness.last_answer
    assert "📦 Other" in harness.last_answer


async def test_language_can_be_switched_and_is_persisted(
    harness: BotHarness, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await harness.send("/language", lang="ru")
    await harness.press(LanguageCb(code="en").pack())

    async with session_factory() as session:
        user = await UserRepository(session).get(1)
    assert user is not None
    assert user.language == "en"


async def test_whitelist_blocks_unknown_users_and_saves_nothing(
    settings: Settings, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    restricted = settings.model_copy(update={"allowed_user_ids": [42]})
    harness = BotHarness(create_dispatcher(restricted, session_factory))

    await harness.send("/start", user_id=1, lang="en")
    await harness.send("/start", user_id=42, lang="en")

    assert harness.answers[0] == t("en", "access_denied")
    assert "Hi!" in harness.answers[1]
    async with session_factory() as session:
        assert await UserRepository(session).get(1) is None
        assert await UserRepository(session).get(42) is not None
