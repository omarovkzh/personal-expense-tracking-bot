import pytest

from app.bot.views import count_label, render_report
from app.db.repositories import CategoryTotal
from app.services.stats import Period, build_report
from tests.harness import BotHarness

NBSP = " "


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (1, "1 расход"),
        (2, "2 расхода"),
        (5, "5 расходов"),
        (11, "11 расходов"),
        (12, "12 расходов"),
        (21, "21 расход"),
        (22, "22 расхода"),
        (100, "100 расходов"),
    ],
)
def test_russian_plural_forms(n: int, expected: str) -> None:
    assert count_label("ru", n) == expected


def test_english_plural_forms() -> None:
    assert (count_label("en", 1), count_label("en", 2)) == ("1 expense", "2 expenses")


def test_render_report_lists_categories_with_percentages() -> None:
    report = build_report([CategoryTotal("food", 75_00, 2), CategoryTotal("transport", 25_00, 1)])

    text = render_report("en", Period.WEEK, report, "KZT")

    assert "This week" in text
    assert f"100{NBSP}₸" in text
    assert "3 expenses" in text
    assert f"🍔 Food — 75{NBSP}₸ (75%)" in text


async def test_empty_report_prompts_to_add_an_expense(harness: BotHarness) -> None:
    await harness.send("/today")

    assert "Расходов пока нет" in harness.last_answer


@pytest.mark.parametrize("command", ["/today", "/week", "/month"])
async def test_reports_include_fresh_expenses(harness: BotHarness, command: str) -> None:
    await harness.send("кофе 1500")
    await harness.send("такси 500")
    await harness.send("кофе 999", user_id=2)  # another user's data must not leak in

    await harness.send(command)

    report = harness.last_answer
    assert f"2{NBSP}000{NBSP}₸" in report
    assert "2 расхода" in report
    assert report.index("Еда") < report.index("Транспорт")  # biggest category first
