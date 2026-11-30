from decimal import Decimal

import pytest

from app.services.parser import ParseError, ParseErrorCode, parse_expense


@pytest.mark.parametrize(
    ("text", "amount", "note", "category"),
    [
        ("кофе 1500", "1500", "кофе", None),
        ("1500 кофе", "1500", "кофе", None),
        ("taxi 2300 transport", "2300", "taxi", "transport"),
        ("такси 2300 транспорт", "2300", "такси", "transport"),
        ("еда 800", "800", None, "food"),
        ("1500", "1500", None, None),
        ("  кофе   1500  ", "1500", "кофе", None),
        ("Обед в кафе 2 500 еда", "2500", "Обед в кафе", "food"),
        ("кофе 1 500", "1500", "кофе", None),
        ("кофе 1500.50", "1500.50", "кофе", None),
        ("кофе 1500,5", "1500.50", "кофе", None),
        ("кофе 1500.", "1500", "кофе", None),
        ("coffee 1.5k", "1500", "coffee", None),
        ("зарплата 1,5к", "1500", "зарплата", None),
        ("ноутбук 2 тыс", "2000", "ноутбук", None),
        ("квартира 1.2м", "1200000", "квартира", None),
        ("аренда 1.500", "1500", "аренда", None),  # 3 decimals = thousands separator
        ("taxi - 2300", "2300", "taxi", None),
    ],
)
def test_valid_messages(text: str, amount: str, note: str | None, category: str | None) -> None:
    result = parse_expense(text)
    assert result.amount == Decimal(amount)
    assert result.note == note
    assert result.category_slug == category


def test_amount_minor_is_integer_cents() -> None:
    assert parse_expense("кофе 1500.50").amount_minor == 150050
    assert parse_expense("кофе 1500").amount_minor == 150000


def test_rounds_half_up_to_two_decimals() -> None:
    assert parse_expense("x 10.125").amount == Decimal("10125")  # 3 decimals → thousands
    assert parse_expense("x 10.1255k").amount == Decimal("10125.50")


def test_last_category_word_wins() -> None:
    result = parse_expense("food 100 transport")
    assert result.category_slug == "transport"
    assert result.note == "food"


def test_note_is_truncated() -> None:
    assert len(parse_expense("а" * 1000 + " 5").note or "") == 255


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("", ParseErrorCode.EMPTY),
        ("   ", ParseErrorCode.EMPTY),
        ("кофе", ParseErrorCode.NO_AMOUNT),
        ("привет как дела", ParseErrorCode.NO_AMOUNT),
        ("кофе1500", ParseErrorCode.NO_AMOUNT),  # digits glued to a word are not an amount
        ("a-500", ParseErrorCode.NO_AMOUNT),
        ("кофе 100 чай 200", ParseErrorCode.MULTIPLE_AMOUNTS),
        ("кофе -500", ParseErrorCode.NON_POSITIVE),
        ("-500", ParseErrorCode.NON_POSITIVE),
        ("кофе 0", ParseErrorCode.NON_POSITIVE),
        ("кофе 0.004", ParseErrorCode.NON_POSITIVE),
        ("кофе 1000000001", ParseErrorCode.TOO_LARGE),
        ("кофе " + "9" * 40, ParseErrorCode.TOO_LARGE),
        ("кофе 2000 млн", ParseErrorCode.TOO_LARGE),
    ],
)
def test_invalid_messages(text: str, code: ParseErrorCode) -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_expense(text)
    assert exc_info.value.code is code


def test_custom_max_amount() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_expense("кофе 501", max_amount=Decimal(500))
    assert exc_info.value.code is ParseErrorCode.TOO_LARGE
    assert parse_expense("кофе 500", max_amount=Decimal(500)).amount == 500
