from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import User
from app.services.expense_service import ExpenseService, resolve_language
from app.services.parser import ParseError, ParseErrorCode
from app.services.stats import Period


@pytest.fixture
async def service(session: AsyncSession, settings: Settings) -> ExpenseService:
    return ExpenseService(session, settings)


@pytest.fixture
async def user(service: ExpenseService) -> User:
    return await service.register_user(1, "ru")


@pytest.mark.parametrize(
    ("code", "expected"),
    [("en-US", "en"), ("ru", "ru"), ("kk", "ru"), (None, "ru"), ("de", "ru")],
)
def test_resolve_language(code: str | None, expected: str) -> None:
    assert resolve_language(code, "ru") == expected


async def test_register_user_applies_settings_defaults(service: ExpenseService) -> None:
    user = await service.register_user(777, "en-GB")
    assert (user.language, user.currency, user.timezone) == ("en", "KZT", "Asia/Almaty")


async def test_category_is_guessed_from_keywords(service: ExpenseService, user: User) -> None:
    expense = await service.add_from_text(user, "кофе 1500")

    assert expense.category.slug == "food"
    assert expense.amount_minor == 150_000
    assert expense.note == "кофе"
    assert expense.currency == "KZT"


async def test_explicit_category_beats_keywords(service: ExpenseService, user: User) -> None:
    expense = await service.add_from_text(user, "taxi 2300 transport")
    assert (expense.category.slug, expense.note) == ("transport", "taxi")

    expense = await service.add_from_text(user, "кофе 500 shopping")
    assert expense.category.slug == "shopping"


async def test_unknown_text_falls_back_to_other(service: ExpenseService, user: User) -> None:
    assert (await service.add_from_text(user, "что-то 100")).category.slug == "other"
    assert (await service.add_from_text(user, "100")).category.slug == "other"


async def test_invalid_input_raises_parse_error_and_saves_nothing(
    service: ExpenseService, user: User
) -> None:
    with pytest.raises(ParseError) as exc_info:
        await service.add_from_text(user, "кофе -5")

    assert exc_info.value.code is ParseErrorCode.NON_POSITIVE
    assert await service.last(user) == []


async def test_max_amount_comes_from_settings(session: AsyncSession) -> None:
    small = Settings(_env_file=None, bot_token="x", max_amount="1000")  # type: ignore[call-arg]
    service = ExpenseService(session, small)
    user = await service.register_user(1, None)

    with pytest.raises(ParseError) as exc_info:
        await service.add_from_text(user, "кофе 1001")
    assert exc_info.value.code is ParseErrorCode.TOO_LARGE


async def test_change_category_and_delete(service: ExpenseService, user: User) -> None:
    expense = await service.add_from_text(user, "что-то 100")

    changed = await service.change_category(user, expense.id, "health")
    assert changed is not None
    assert changed.category.slug == "health"
    assert await service.change_category(user, expense.id, "nonsense") is None

    assert await service.delete(user, expense.id) is True
    assert await service.delete(user, expense.id) is False


async def test_report_for_today(service: ExpenseService, user: User) -> None:
    await service.add_from_text(user, "кофе 1500")
    await service.add_from_text(user, "такси 500")

    report = await service.report(user, Period.TODAY)
    assert report.total_minor == 2000_00
    assert [c.slug for c in report.categories] == ["food", "transport"]

    far_future = datetime(2100, 1, 1, tzinfo=UTC)
    assert (await service.report(user, Period.TODAY, now=far_future)).count == 0


async def test_export_csv_counts_rows(service: ExpenseService, user: User) -> None:
    await service.add_from_text(user, "кофе 1500")
    data, count = await service.export_csv(user)

    assert count == 1
    assert b"food" in data
