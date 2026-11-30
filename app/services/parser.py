"""Parse a free-form message like "кофе 1500" or "taxi 2300 transport".

Pure function, no I/O and no Telegram imports, so it is trivial to unit-test.
Failures are reported with ``ParseError`` carrying a machine-readable ``code``;
the bot layer turns the code into a friendly, translated reply.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from app.services.categories import CATEGORY_ALIASES
from app.services.text import normalize

DEFAULT_MAX_AMOUNT = Decimal("1000000000")
MAX_NOTE_LENGTH = 255
_CENT = Decimal("0.01")
_MAX_DIGITS = 18

# One number: optional minus, integer part (digits may be grouped with spaces: "1 500"),
# optional decimal part, optional multiplier suffix ("k"/"к"/"тыс" = ×1000, "m"/"м"/"млн" = ×1e6).
# The lookbehind/lookahead keep us from grabbing digits glued to words ("5th", "a-500").
_AMOUNT_RE = re.compile(
    r"""
    (?<![\w.,-])
    (?P<sign>-)?
    (?P<int>\d{1,3}(?:[ \u00a0]\d{3})+|\d+)
    (?:(?P<sep>[.,])(?P<frac>\d+))?
    (?P<suffix>\s?(?:тыс\.?|млн)|[kкmм])?
    (?!\w)
    """,
    re.VERBOSE | re.IGNORECASE,
)
_SUFFIX_MULTIPLIERS = {
    "k": 1_000,
    "к": 1_000,
    "тыс": 1_000,
    "m": 1_000_000,
    "м": 1_000_000,
    "млн": 1_000_000,
}
_EDGE_PUNCTUATION = " -–—,;:.!?()"


class ParseErrorCode(StrEnum):
    """Why a message could not be turned into an expense."""

    EMPTY = "empty"
    NO_AMOUNT = "no_amount"
    MULTIPLE_AMOUNTS = "multiple_amounts"
    NON_POSITIVE = "non_positive"
    TOO_LARGE = "too_large"


class ParseError(ValueError):
    """Raised when the text is not a valid expense."""

    def __init__(self, code: ParseErrorCode) -> None:
        super().__init__(code.value)
        self.code = code


@dataclass(frozen=True, slots=True)
class ParsedExpense:
    """Result of parsing. ``category_slug`` is set only if the user named a category."""

    amount: Decimal
    note: str | None
    category_slug: str | None

    @property
    def amount_minor(self) -> int:
        """Amount in minor units (tiyn/cents) — what we store in the DB."""
        return int(self.amount * 100)


def _to_amount(match: re.Match[str]) -> Decimal:
    int_part = "".join(match["int"].split())
    if len(int_part.lstrip("0")) > _MAX_DIGITS:
        raise ParseError(ParseErrorCode.TOO_LARGE)  # also keeps Decimal within its precision
    suffix = (match["suffix"] or "").strip().casefold().rstrip(".")
    frac = match["frac"]
    if frac and len(frac) == 3 and not suffix and not int_part.startswith("0"):
        # "1.500" / "1,500" is a thousands separator, not 1.5: three decimals make no
        # sense for money, and silently being off by 1000x would be far worse.
        value = Decimal(int_part + frac)
    elif frac:
        value = Decimal(f"{int_part}.{frac}")
    else:
        value = Decimal(int_part)
    value *= _SUFFIX_MULTIPLIERS.get(suffix, 1)
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def _extract_category(
    tokens: list[str], aliases: Mapping[str, str]
) -> tuple[list[str], str | None]:
    """Pull an explicit category word out of the tokens (the last one wins)."""
    for index in range(len(tokens) - 1, -1, -1):
        slug = aliases.get(normalize(tokens[index].strip(_EDGE_PUNCTUATION)))
        if slug:
            return tokens[:index] + tokens[index + 1 :], slug
    return tokens, None


def parse_expense(
    text: str,
    *,
    max_amount: Decimal = DEFAULT_MAX_AMOUNT,
    category_aliases: Mapping[str, str] = CATEGORY_ALIASES,
) -> ParsedExpense:
    """Turn "кофе 1500" into ``ParsedExpense(1500, "кофе", None)``.

    Rules: exactly one number anywhere in the text; the last word that names a
    category (slug or translation) becomes the explicit category; the remaining
    words are the note.

    Raises:
        ParseError: empty text, no/multiple numbers, non-positive or too-large amount.
    """
    text = text.strip()
    if not text:
        raise ParseError(ParseErrorCode.EMPTY)

    matches = list(_AMOUNT_RE.finditer(text))
    if not matches:
        raise ParseError(ParseErrorCode.NO_AMOUNT)
    if len(matches) > 1:
        raise ParseError(ParseErrorCode.MULTIPLE_AMOUNTS)

    match = matches[0]
    amount = _to_amount(match)
    if match["sign"] or amount <= 0:
        raise ParseError(ParseErrorCode.NON_POSITIVE)
    if amount > max_amount:
        raise ParseError(ParseErrorCode.TOO_LARGE)

    rest = f"{text[: match.start()]} {text[match.end() :]}".split()
    tokens, category_slug = _extract_category(rest, category_aliases)
    note = " ".join(tokens).strip(_EDGE_PUNCTUATION)[:MAX_NOTE_LENGTH] or None
    return ParsedExpense(amount=amount, note=note, category_slug=category_slug)
