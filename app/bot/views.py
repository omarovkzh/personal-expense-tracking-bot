"""Pure text rendering of domain objects (no aiogram calls), so it is easy to test."""

from collections.abc import Sequence
from html import escape
from zoneinfo import ZoneInfo

from app.bot.texts import t
from app.db.models import Expense
from app.services.categories import CATEGORIES_BY_SLUG
from app.services.money import format_money
from app.services.stats import Period, Report


def category_label(language: str, slug: str) -> tuple[str, str]:
    """(emoji, translated name) for a category slug; unknown slugs degrade gracefully."""
    category = CATEGORIES_BY_SLUG.get(slug)
    return (category.emoji, category.name(language)) if category else ("📦", slug)


def render_saved(language: str, expense: Expense) -> str:
    """The confirmation shown after saving (or re-categorising) an expense."""
    emoji, name = category_label(language, expense.category.slug)
    note = f" · {escape(expense.note)}" if expense.note else ""
    return t(
        language,
        "saved",
        amount=format_money(expense.amount_minor, expense.currency),
        emoji=emoji,
        category=name,
        note=note,
    )


def count_label(language: str, n: int) -> str:
    """ "1 expense" / "5 расходов" with correct plural forms."""
    if language == "ru":
        if n % 10 == 1 and n % 100 != 11:
            word = "расход"
        elif 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            word = "расхода"
        else:
            word = "расходов"
    else:
        word = "expense" if n == 1 else "expenses"
    return f"{n} {word}"


def render_report(language: str, period: Period, report: Report, currency: str) -> str:
    """Total plus a per-category breakdown for /today, /week, /month."""
    period_name = t(language, f"period_{period.value}")
    if report.count == 0:
        return t(language, "report_empty", period=period_name)
    lines = []
    for share in report.categories:
        emoji, name = category_label(language, share.slug)
        lines.append(
            t(
                language,
                "report_line",
                emoji=emoji,
                category=name,
                amount=format_money(share.total_minor, currency),
                percent=share.percent,
            )
        )
    return t(
        language,
        "report",
        period=period_name,
        total=format_money(report.total_minor, currency),
        count=count_label(language, report.count),
        lines="\n".join(lines),
    )


def render_last(language: str, expenses: Sequence[Expense], tz: ZoneInfo) -> str:
    """Numbered list of the latest expenses in the user's local time."""
    if not expenses:
        return t(language, "last_empty")
    lines = []
    for number, expense in enumerate(expenses, start=1):
        emoji, _ = category_label(language, expense.category.slug)
        when = expense.created_at.astimezone(tz).strftime("%d.%m %H:%M")
        note = f" · {escape(expense.note)}" if expense.note else ""
        amount = format_money(expense.amount_minor, expense.currency)
        lines.append(f"{number}. {when} · {emoji} {amount}{note}")
    return t(language, "last_title", lines="\n".join(lines))
