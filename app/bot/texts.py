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
    },
}


def t(language: str, key: str, **kwargs: object) -> str:
    """Translate ``key`` into ``language`` (falls back to English), formatting placeholders."""
    lang = language if language in SUPPORTED_LANGUAGES else "en"
    return TEXTS[lang][key].format(**kwargs)
