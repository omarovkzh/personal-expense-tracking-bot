"""All user-facing strings, per language. Handlers never hard-code text.

Messages are sent with HTML parse mode: anything user-supplied (notes) must be
escaped with ``html.escape`` by the caller before being passed in.
"""

from app.core.config import SUPPORTED_LANGUAGES

TEXTS: dict[str, dict[str, str]] = {
    "ru": {
        "start": (
            "👋 <b>Привет!</b> Я записываю твои расходы.\n\n"
            "Просто напиши сообщение:\n"
            "<code>кофе 1500</code>\n"
            "<code>такси 2300 транспорт</code>\n"
            "<code>1 500 обед в кафе</code>\n\n"
            "Сумма: <code>1500</code>, <code>1 500</code>, <code>1.5к</code>. "
            "Категорию я определю сам — или назови её словом.\n\n"
            "<b>Команды</b>\n"
            "/today — расходы за сегодня\n"
            "/week — за неделю\n"
            "/month — за месяц\n"
            "/last — последние 10 расходов\n"
            "/categories — список категорий\n"
            "/export — выгрузка в CSV\n"
            "/language — язык интерфейса"
        ),
        "categories_title": "<b>Категории</b>\n\n{items}\n\nМожно указать категорию словом: "
        "<code>такси 2300 транспорт</code>",
        "language_prompt": "Выбери язык интерфейса:",
        "language_changed": "Язык интерфейса: русский 🇷🇺",
        "access_denied": "⛔ У тебя нет доступа к этому боту.",
        "error_generic": "⚠️ Что-то пошло не так. Попробуй ещё раз позже.",
        "saved": "✅ Записано: <b>{amount}</b>\n{emoji} {category}{note}",
        "btn_ok": "👍 Верно",
        "btn_change": "✏️ Изменить категорию",
        "choose_category": "Выбери категорию:",
        "category_changed": "Категория изменена",
        "expense_not_found": "Расход не найден — возможно, он уже удалён.",
        "unknown_command": "Не знаю такой команды. Список команд — /start",
        "err_empty": "Напиши расход, например: <code>кофе 1500</code>",
        "err_no_amount": "Не нашёл сумму 🤔 Напиши, например: <code>кофе 1500</code>",
        "err_multiple_amounts": (
            "Нашёл несколько чисел и не понял, какое из них сумма. "
            "Оставь одно, например: <code>кофе 1500</code>"
        ),
        "err_non_positive": "Сумма должна быть больше нуля.",
        "err_too_large": "Слишком большая сумма. Проверь, нет ли лишних нулей 🙂",
        "period_today": "Сегодня",
        "period_week": "Эта неделя",
        "period_month": "Этот месяц",
        "report": "📊 <b>{period}</b>\nВсего: <b>{total}</b> ({count})\n\n{lines}",
        "report_line": "{emoji} {category} — {amount} ({percent}%)",
        "report_empty": "📊 <b>{period}</b>\nРасходов пока нет. Напиши, например: "
        "<code>кофе 1500</code>",
        "last_title": "🕘 <b>Последние расходы</b>\n\n{lines}\n\nНажми на кнопку, чтобы удалить.",
        "last_empty": "Расходов пока нет. Напиши, например: <code>кофе 1500</code>",
        "deleted": "Удалено",
        "export_empty": "Пока нечего выгружать — расходов нет.",
        "export_caption": "📎 Все расходы: {count}",
    },
    "en": {
        "start": (
            "👋 <b>Hi!</b> I keep track of your expenses.\n\n"
            "Just send me a message:\n"
            "<code>coffee 1500</code>\n"
            "<code>taxi 2300 transport</code>\n"
            "<code>1 500 lunch at a cafe</code>\n\n"
            "Amount: <code>1500</code>, <code>1 500</code>, <code>1.5k</code>. "
            "I'll guess the category — or name it yourself.\n\n"
            "<b>Commands</b>\n"
            "/today — spending today\n"
            "/week — this week\n"
            "/month — this month\n"
            "/last — last 10 expenses\n"
            "/categories — list of categories\n"
            "/export — export to CSV\n"
            "/language — interface language"
        ),
        "categories_title": "<b>Categories</b>\n\n{items}\n\nYou can name a category in the "
        "message: <code>taxi 2300 transport</code>",
        "language_prompt": "Choose the interface language:",
        "language_changed": "Interface language: English 🇬🇧",
        "access_denied": "⛔ You don't have access to this bot.",
        "error_generic": "⚠️ Something went wrong. Please try again later.",
        "saved": "✅ Saved: <b>{amount}</b>\n{emoji} {category}{note}",
        "btn_ok": "👍 Correct",
        "btn_change": "✏️ Change category",
        "choose_category": "Choose a category:",
        "category_changed": "Category changed",
        "expense_not_found": "Expense not found — it may have been deleted already.",
        "unknown_command": "I don't know that command. See /start for the list.",
        "err_empty": "Send an expense, e.g. <code>coffee 1500</code>",
        "err_no_amount": "I couldn't find an amount 🤔 Try: <code>coffee 1500</code>",
        "err_multiple_amounts": (
            "I found several numbers and can't tell which one is the amount. "
            "Keep just one, e.g. <code>coffee 1500</code>"
        ),
        "err_non_positive": "The amount must be greater than zero.",
        "err_too_large": "That amount is too large. Check for extra zeros 🙂",
        "period_today": "Today",
        "period_week": "This week",
        "period_month": "This month",
        "report": "📊 <b>{period}</b>\nTotal: <b>{total}</b> ({count})\n\n{lines}",
        "report_line": "{emoji} {category} — {amount} ({percent}%)",
        "report_empty": "📊 <b>{period}</b>\nNo expenses yet. Try sending: "
        "<code>coffee 1500</code>",
        "last_title": "🕘 <b>Latest expenses</b>\n\n{lines}\n\nTap a button to delete one.",
        "last_empty": "No expenses yet. Try sending: <code>coffee 1500</code>",
        "deleted": "Deleted",
        "export_empty": "Nothing to export yet — you have no expenses.",
        "export_caption": "📎 All expenses: {count}",
    },
}


def t(language: str, key: str, **kwargs: object) -> str:
    """Translate ``key`` into ``language`` (falls back to English), formatting placeholders."""
    lang = language if language in SUPPORTED_LANGUAGES else "en"
    return TEXTS[lang][key].format(**kwargs)
