import pytest
from aiogram.methods import (
    AnswerCallbackQuery,
    EditMessageReplyMarkup,
    EditMessageText,
    SendMessage,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.keyboards import CategoryCb, ExpenseCb
from app.db.repositories import ExpenseRepository
from tests.harness import BotHarness

NBSP = " "


def button_texts(markup) -> list[str]:  # type: ignore[no-untyped-def]
    return [b.text for row in markup.inline_keyboard for b in row]


async def test_free_form_message_is_saved_with_guessed_category(harness: BotHarness) -> None:
    await harness.send("кофе 1500")

    answer = harness.last_answer
    assert f"1{NBSP}500{NBSP}₸" in answer
    assert "🍔 Еда" in answer
    assert "кофе" in answer
    markup = harness.calls_of(SendMessage)[-1].reply_markup
    assert button_texts(markup) == ["👍 Верно", "✏️ Изменить категорию"]


async def test_explicit_category_and_english_ui(harness: BotHarness) -> None:
    await harness.send("taxi 2300 transport", lang="en")

    assert "🚕 Transport" in harness.last_answer
    assert "taxi" in harness.last_answer


@pytest.mark.parametrize(
    ("text", "expected_fragment"),
    [
        ("кофе", "Не нашёл сумму"),
        ("привет", "Не нашёл сумму"),
        ("кофе -500", "больше нуля"),
        ("кофе 0", "больше нуля"),
        ("кофе 100 чай 200", "несколько чисел"),
        ("кофе 99999999999999", "Слишком большая"),
    ],
)
async def test_bad_input_gets_a_friendly_reply_and_is_not_saved(
    harness: BotHarness,
    session_factory: async_sessionmaker[AsyncSession],
    text: str,
    expected_fragment: str,
) -> None:
    await harness.send(text)

    assert expected_fragment in harness.last_answer
    async with session_factory() as session:
        assert await ExpenseRepository(session).last(1) == []


async def test_user_text_is_html_escaped(harness: BotHarness) -> None:
    await harness.send("<b>hack</b> 100")

    assert "&lt;b&gt;hack&lt;/b&gt;" in harness.last_answer


async def test_unknown_command_and_non_text(harness: BotHarness) -> None:
    await harness.send("/nope 100")

    assert "Не знаю такой команды" in harness.last_answer


async def test_confirm_button_removes_keyboard(harness: BotHarness) -> None:
    await harness.send("кофе 1500")
    await harness.press(ExpenseCb(action="ok", expense_id=1).pack())

    edit = harness.calls_of(EditMessageReplyMarkup)[-1]
    assert edit.reply_markup is None


async def test_change_category_flow(
    harness: BotHarness, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await harness.send("что-то 700")  # -> other
    await harness.press(ExpenseCb(action="pick", expense_id=1).pack())

    picker = harness.calls_of(EditMessageReplyMarkup)[-1].reply_markup
    assert len(button_texts(picker)) == 7

    await harness.press(CategoryCb(expense_id=1, slug="health").pack())

    assert "💊 Здоровье" in harness.calls_of(EditMessageText)[-1].text
    async with session_factory() as session:
        (expense,) = await ExpenseRepository(session).last(1)
    assert expense.category.slug == "health"


async def test_cannot_change_someone_elses_expense(
    harness: BotHarness, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await harness.send("кофе 1500", user_id=1)
    await harness.press(CategoryCb(expense_id=1, slug="health").pack(), user_id=2)

    alert = harness.calls_of(AnswerCallbackQuery)[-1]
    assert alert.show_alert is True
    assert harness.calls_of(EditMessageText) == []
    async with session_factory() as session:
        (expense,) = await ExpenseRepository(session).last(1)
    assert expense.category.slug == "food"
