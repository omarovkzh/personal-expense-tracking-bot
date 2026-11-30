"""Guess a category from a note using simple keyword rules.

Rules are *prefixes* matched at the start of a word, which copes with Russian
inflection ("аптек" matches "аптека", "аптеке", "аптеку") without a stemmer.
When several categories match, the keyword that appears earliest in the text
wins (ties → longest keyword), so "кофе после такси" is food.
"""

import re
from collections.abc import Mapping, Sequence

from app.services.categories import OTHER_SLUG
from app.services.text import normalize

DEFAULT_RULES: Mapping[str, Sequence[str]] = {
    "food": (
        "еда",
        "кофе",
        "coffee",
        "латте",
        "капучино",
        "чай",
        "обед",
        "ужин",
        "завтрак",
        "перекус",
        "ланч",
        "lunch",
        "dinner",
        "breakfast",
        "кафе",
        "cafe",
        "ресторан",
        "restaurant",
        "пицц",
        "pizza",
        "бургер",
        "burger",
        "суши",
        "sushi",
        "шаурм",
        "продукт",
        "grocer",
        "супермаркет",
        "supermarket",
        "glovo",
        "wolt",
        "булочк",
        "столов",
        "fastfood",
        "фастфуд",
        "starbucks",
    ),
    "transport": (
        "такси",
        "taxi",
        "uber",
        "bolt",
        "indrive",
        "яндекс го",
        "yandex go",
        "метро",
        "metro",
        "автобус",
        "bus",
        "бензин",
        "заправк",
        "petrol",
        "fuel",
        "gasoline",
        "парковк",
        "parking",
        "проезд",
        "самокат",
        "каршеринг",
        "поезд",
        "train",
        "авиабилет",
        "flight",
        "электричк",
    ),
    "housing": (
        "аренд",
        "квартир",
        "rent",
        "коммунал",
        "жкх",
        "utilities",
        "электричеств",
        "electricity",
        "интернет",
        "internet",
        "wifi",
        "отоплен",
        "ремонт",
        "repair",
    ),
    "health": (
        "аптек",
        "pharmacy",
        "лекарств",
        "врач",
        "doctor",
        "клиник",
        "clinic",
        "стоматолог",
        "dentist",
        "анализ",
        "витамин",
        "больниц",
        "hospital",
        "массаж",
        "спортзал",
        "gym",
        "фитнес",
        "fitness",
    ),
    "entertainment": (
        "кино",
        "cinema",
        "movie",
        "театр",
        "theatre",
        "концерт",
        "concert",
        "steam",
        "netflix",
        "spotify",
        "youtube",
        "подписк",
        "subscription",
        "боулинг",
        "bowling",
        "караоке",
        "karaoke",
        "квест",
    ),
    "shopping": (
        "одежд",
        "clothes",
        "кроссовк",
        "обув",
        "shoes",
        "wildberries",
        "ozon",
        "amazon",
        "aliexpress",
        "техник",
        "наушник",
        "headphones",
        "телефон",
        "подарок",
        "gift",
        "мебел",
        "furniture",
    ),
}


class KeywordCategorizer:
    """Maps free text to a category slug using prefix keywords; falls back to "other"."""

    def __init__(
        self,
        rules: Mapping[str, Sequence[str]] = DEFAULT_RULES,
        *,
        fallback: str = OTHER_SLUG,
    ) -> None:
        self._fallback = fallback
        self._patterns: list[tuple[str, re.Pattern[str]]] = []
        for slug, keywords in rules.items():
            # Longest first so "яндекс го" is preferred over a shorter shared prefix.
            alternatives = "|".join(
                re.escape(normalize(k)) for k in sorted(keywords, key=len, reverse=True)
            )
            self._patterns.append((slug, re.compile(rf"(?<!\w)(?:{alternatives})")))

    def categorize(self, text: str | None) -> str:
        """Return the best-matching category slug for ``text``."""
        if not text:
            return self._fallback
        normalized = normalize(text)
        best_slug = self._fallback
        best_key: tuple[int, int] | None = None  # (start, -length): smaller is better
        for slug, pattern in self._patterns:
            match = pattern.search(normalized)
            if match is None:
                continue
            key = (match.start(), -(match.end() - match.start()))
            if best_key is None or key < best_key:
                best_slug, best_key = slug, key
        return best_slug
