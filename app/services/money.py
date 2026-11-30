"""Money formatting. Amounts are integer minor units (1/100 of the currency)."""

_SYMBOLS = {"KZT": "₸", "USD": "$", "EUR": "€", "RUB": "₽"}
_NBSP = " "  # keeps "1 500 ₸" from wrapping in the middle


def format_money(amount_minor: int, currency: str) -> str:
    """1500000 KZT -> "15 000 ₸"; 150050 KZT -> "1 500.50 ₸"."""
    sign = "-" if amount_minor < 0 else ""
    major, minor = divmod(abs(amount_minor), 100)
    text = f"{major:,}".replace(",", _NBSP)
    if minor:
        text += f".{minor:02d}"
    return f"{sign}{text}{_NBSP}{_SYMBOLS.get(currency, currency)}"
