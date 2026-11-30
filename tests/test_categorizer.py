import pytest

from app.services.categories import CATEGORY_ALIASES, DEFAULT_CATEGORIES
from app.services.categorizer import DEFAULT_RULES, KeywordCategorizer


@pytest.fixture
def categorizer() -> KeywordCategorizer:
    return KeywordCategorizer()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("кофе", "food"),
        ("Кофе с собой", "food"),
        ("coffee", "food"),
        ("обед в кафе", "food"),
        ("продукты", "food"),
        ("такси", "transport"),
        ("Taxi домой", "transport"),
        ("метро", "transport"),
        ("бензин", "transport"),
        ("аптека", "health"),
        ("в аптеке", "health"),  # inflected form matched by prefix
        ("кино", "entertainment"),
        ("Netflix", "entertainment"),
        ("кроссовки", "shopping"),
        ("аренда квартиры", "housing"),
        ("ЖКХ", "housing"),
        ("ёлка", "other"),
        ("что-то непонятное", "other"),
        ("", "other"),
        (None, "other"),
    ],
)
def test_keyword_rules(categorizer: KeywordCategorizer, text: str | None, expected: str) -> None:
    assert categorizer.categorize(text) == expected


def test_earliest_keyword_wins(categorizer: KeywordCategorizer) -> None:
    assert categorizer.categorize("кофе после такси") == "food"
    assert categorizer.categorize("такси до аптеки") == "transport"


def test_keywords_match_word_starts_only(categorizer: KeywordCategorizer) -> None:
    # A keyword in the middle of another word must never match.
    assert categorizer.categorize("отакси") == "other"


def test_custom_rules_and_fallback() -> None:
    custom = KeywordCategorizer({"pets": ("корм",)}, fallback="misc")
    assert custom.categorize("корм для кота") == "pets"
    assert custom.categorize("кофе") == "misc"


def test_every_rule_targets_a_known_category() -> None:
    known = {c.slug for c in DEFAULT_CATEGORIES}
    assert set(DEFAULT_RULES) <= known


def test_category_aliases_cover_slugs_and_both_languages() -> None:
    assert CATEGORY_ALIASES["food"] == "food"
    assert CATEGORY_ALIASES["еда"] == "food"
    assert CATEGORY_ALIASES["жилье"] == "housing"  # "Жильё" normalised (ё→е)
    assert CATEGORY_ALIASES["entertainment"] == "entertainment"
