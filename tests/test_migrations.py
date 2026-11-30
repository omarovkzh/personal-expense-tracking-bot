"""The Alembic migration must build exactly the schema the ORM models describe."""

from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text

from app.db.base import Base
from app.services.categories import DEFAULT_CATEGORIES

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def alembic_cfg(tmp_path: Path) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    return cfg


def sync_engine(tmp_path: Path):  # type: ignore[no-untyped-def]
    return create_engine(f"sqlite:///{tmp_path / 'test.db'}")


def test_upgrade_matches_models_and_seeds_categories(alembic_cfg: Config, tmp_path: Path) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = sync_engine(tmp_path)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
        slugs = [row[0] for row in conn.execute(text("SELECT slug FROM categories ORDER BY id"))]
    engine.dispose()

    assert diff == []
    assert slugs == [c.slug for c in DEFAULT_CATEGORIES]


def test_downgrade_removes_all_tables(alembic_cfg: Config, tmp_path: Path) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")

    engine = sync_engine(tmp_path)
    with engine.connect() as conn:
        tables = {
            row[0]
            for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        }
    engine.dispose()

    assert tables <= {"alembic_version"}
