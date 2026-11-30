import pytest

from app.services.money import format_money


@pytest.mark.parametrize(
    ("minor", "currency", "expected"),
    [
        (150_000, "KZT", "1 500 ₸"),
        (150_050, "KZT", "1 500.50 ₸"),
        (5, "KZT", "0.05 ₸"),
        (123_456_789_00, "USD", "123 456 789 $"),
        (100, "GBP", "1 GBP"),  # unknown currency falls back to its code
    ],
)
def test_format_money(minor: int, currency: str, expected: str) -> None:
    assert format_money(minor, currency) == expected
