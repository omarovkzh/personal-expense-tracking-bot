from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.factory import create_dispatcher
from app.core.config import Settings
from app.db.base import Base
from app.db.repositories import CategoryRepository, UserRepository
from app.db.session import create_engine, create_session_factory
from tests.harness import BotHarness


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Fresh in-memory SQLite database per test, schema created and categories seeded."""
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with create_session_factory(engine)() as db_session:
        await CategoryRepository(db_session).seed_defaults()
        await UserRepository(db_session).get_or_create(
            1, language="ru", timezone="Asia/Almaty", currency="KZT"
        )
        await UserRepository(db_session).get_or_create(
            2, language="en", timezone="Asia/Almaty", currency="KZT"
        )
        yield db_session
    await engine.dispose()


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, bot_token="123:test")  # type: ignore[call-arg]


@pytest.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """In-memory DB with schema + seeded categories, as a session factory (for bot tests)."""
    engine = create_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = create_session_factory(engine)
    async with factory.begin() as db_session:
        await CategoryRepository(db_session).seed_defaults()
    yield factory
    await engine.dispose()


@pytest.fixture
async def harness(
    settings: Settings, session_factory: async_sessionmaker[AsyncSession]
) -> BotHarness:
    return BotHarness(create_dispatcher(settings, session_factory))
