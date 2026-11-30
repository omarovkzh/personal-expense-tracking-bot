import csv
import io

from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendDocument, SendMessage
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.bot.commands import set_bot_commands
from app.bot.keyboards import DeleteCb
from app.db.repositories import ExpenseRepository
from tests.harness import BotHarness


def button_data(markup) -> list[str]:  # type: ignore[no-untyped-def]
    return [b.callback_data for row in markup.inline_keyboard for b in row]


async def test_last_lists_newest_first_with_a_delete_button_each(harness: BotHarness) -> None:
    await harness.send("кофе 100")
    await harness.send("такси 200")

    await harness.send("/last")

    send = harness.calls_of(SendMessage)[-1]
    assert send.text.index("такси") < send.text.index("кофе")
    assert len(button_data(send.reply_markup)) == 2


async def test_last_is_limited_to_ten(harness: BotHarness) -> None:
    for i in range(1, 13):
        await harness.send(f"кофе {i}00")

    await harness.send("/last")

    assert len(button_data(harness.calls_of(SendMessage)[-1].reply_markup)) == 10


async def test_last_when_empty(harness: BotHarness) -> None:
    await harness.send("/last")

    assert "Расходов пока нет" in harness.last_answer


async def test_delete_button_removes_expense_and_refreshes_list(
    harness: BotHarness, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await harness.send("кофе 100")
    await harness.send("такси 200")

    await harness.press(DeleteCb(expense_id=1).pack())

    refreshed = harness.calls_of(EditMessageText)[-1]
    assert "кофе" not in refreshed.text
    assert "такси" in refreshed.text
    async with session_factory() as session:
        assert [e.note for e in await ExpenseRepository(session).last(1)] == ["такси"]


async def test_deleting_twice_or_someone_elses_expense_is_safe(
    harness: BotHarness, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    await harness.send("кофе 100", user_id=1)

    await harness.press(DeleteCb(expense_id=1).pack(), user_id=2)  # not the owner
    assert harness.calls_of(AnswerCallbackQuery)[-1].show_alert is True
    async with session_factory() as session:
        assert len(await ExpenseRepository(session).last(1)) == 1

    await harness.press(DeleteCb(expense_id=1).pack(), user_id=1)
    await harness.press(DeleteCb(expense_id=1).pack(), user_id=1)  # already gone
    assert harness.calls_of(AnswerCallbackQuery)[-1].show_alert is True


async def test_export_sends_csv_document(harness: BotHarness) -> None:
    await harness.send("кофе 1500")
    await harness.send("такси 2300 transport")

    await harness.send("/export")

    document = harness.calls_of(SendDocument)[-1]
    assert document.document.filename.startswith("expenses_")
    assert document.document.filename.endswith(".csv")
    rows = list(csv.reader(io.StringIO(document.document.data.decode("utf-8-sig"))))
    assert [r[2:] for r in rows[1:]] == [
        ["1500.00", "KZT", "food", "кофе"],
        ["2300.00", "KZT", "transport", "такси"],
    ]
    assert "2" in document.caption


async def test_export_when_empty(harness: BotHarness) -> None:
    await harness.send("/export")

    assert harness.calls_of(SendDocument) == []
    assert "нечего выгружать" in harness.last_answer


async def test_command_menu_is_registered_for_both_languages(harness: BotHarness) -> None:
    await set_bot_commands(harness.bot)

    menus = harness.session.calls[-2:]
    assert [m.language_code for m in menus] == [None, "ru"]
    assert {c.command for c in menus[0].commands} == {c.command for c in menus[1].commands}
