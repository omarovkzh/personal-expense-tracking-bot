"""Category definitions: single source of truth for slugs, names and emoji.

The database only stores the ``slug`` (see ``app.db.models.Category``); how a
category is *presented* (emoji, translated name) is a UI concern and lives here.
"""

from dataclasses import dataclass
from types import MappingProxyType

from app.services.text import normalize

OTHER_SLUG = "other"


@dataclass(frozen=True, slots=True)
class CategoryDef:
    """A spending category and its per-language display names."""

    slug: str
    emoji: str
    names: tuple[tuple[str, str], ...]  # (language, name) pairs; frozen-friendly

    def name(self, language: str) -> str:
        """Display name in ``language``, falling back to English."""
        by_lang = dict(self.names)
        return by_lang.get(language) or by_lang["en"]


DEFAULT_CATEGORIES: tuple[CategoryDef, ...] = (
    CategoryDef("food", "🍔", (("en", "Food"), ("ru", "Еда"))),
    CategoryDef("transport", "🚕", (("en", "Transport"), ("ru", "Транспорт"))),
    CategoryDef("housing", "🏠", (("en", "Housing"), ("ru", "Жильё"))),
    CategoryDef("health", "💊", (("en", "Health"), ("ru", "Здоровье"))),
    CategoryDef("entertainment", "🎬", (("en", "Entertainment"), ("ru", "Развлечения"))),
    CategoryDef("shopping", "🛍", (("en", "Shopping"), ("ru", "Покупки"))),
    CategoryDef(OTHER_SLUG, "📦", (("en", "Other"), ("ru", "Другое"))),
)

CATEGORIES_BY_SLUG = MappingProxyType({c.slug: c for c in DEFAULT_CATEGORIES})


def _build_aliases() -> dict[str, str]:
    """Words a user may type to name a category explicitly: slug and every translation."""
    aliases: dict[str, str] = {}
    for category in DEFAULT_CATEGORIES:
        aliases[normalize(category.slug)] = category.slug
        for _, name in category.names:
            aliases[normalize(name)] = category.slug
    return aliases


CATEGORY_ALIASES = MappingProxyType(_build_aliases())
