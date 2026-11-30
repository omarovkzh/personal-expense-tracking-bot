# Expense Tracker Bot

[![CI](https://github.com/omarovkzh/personal-expense-tracking-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/omarovkzh/personal-expense-tracking-bot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230)

A Telegram bot for tracking personal expenses with plain-text messages. Send
`кофе 1500` or `taxi 2300 transport`, and the bot saves the amount, guesses the
category, and gives you daily / weekly / monthly summaries and a CSV export.
The interface is available in **Russian and English**. The default currency is KZT (₸).

Built as a portfolio project: layered architecture, business logic kept free of
Telegram code and covered by unit tests, async database access, migrations, CI and Docker.

## Features

- **Free-form input**: `кофе 1500`, `1500 кофе`, `1 500 обед в кафе`, `coffee 1.5k`, `taxi 2300 transport`
- **Automatic categories** from keyword rules (RU + EN); explicit category word overrides the guess; falls back to *other*
- **Inline buttons** after saving: confirm the category or change it
- **Reports**: `/today`, `/week`, `/month`: total plus per-category breakdown with percentages
- **History**: `/last` shows the last 10 expenses, each with a delete button
- **CSV export**: `/export` (UTF-8 with BOM so Excel opens it correctly)
- **Two languages**: picked from your Telegram language, switch with `/language`
- **Friendly errors** for missing amounts, negative/zero amounts, several numbers, absurdly large amounts
- **Optional whitelist** (`ALLOWED_USER_IDS`) to keep a personal bot private

| Command | Description |
|---|---|
| `/start`, `/help` | Greeting and usage guide |
| `/today` `/week` `/month` | Spending summary (the week starts on Monday) |
| `/last` | Last 10 expenses with delete buttons |
| `/categories` | List categories |
| `/export` | All expenses as a CSV file |
| `/language` | Switch between Русский / English |

## Tech stack

Python 3.11+ · [aiogram 3](https://docs.aiogram.dev/) · SQLAlchemy 2 (async) + SQLite via aiosqlite
(PostgreSQL-ready) · Alembic · pydantic-settings · pytest + pytest-asyncio · ruff · Docker · GitHub Actions

## Quick start

With Docker (3 commands):

```bash
git clone https://github.com/omarovkzh/personal-expense-tracking-bot.git && cd personal-expense-tracking-bot
cp .env.example .env   # then put the token from @BotFather into BOT_TOKEN
docker compose up -d --build
```

Without Docker (needs Python 3.11+; check with `python --version`):

```bash
python -m venv .venv && source .venv/bin/activate && pip install --upgrade pip && pip install -e ".[dev]"
cp .env.example .env   # then put the token from @BotFather into BOT_TOKEN
alembic upgrade head && python -m app.main
```

> Upgrading `pip` first matters: pip older than 21.3 can't do editable installs of
> `pyproject.toml`-only projects and fails with *"File setup.py or setup.cfg not found"*.
> On macOS the default `python` may be the old system 3.9, so use `python3.12` (`brew install python@3.12`).

### Configuration

All settings come from environment variables / `.env` (see [`.env.example`](.env.example)). Secrets are never in the code.

| Variable | Default | Description |
|---|---|---|
| `BOT_TOKEN` | required | Token from [@BotFather](https://t.me/BotFather) |
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/expenses.db` | Any SQLAlchemy async URL |
| `ALLOWED_USER_IDS` | empty (everyone) | Comma-separated Telegram user ids allowed to use the bot |
| `DEFAULT_CURRENCY` | `KZT` | Currency for new users |
| `DEFAULT_TIMEZONE` | `Asia/Almaty` | Used for "today / week / month" boundaries |
| `DEFAULT_LANGUAGE` | `ru` | Fallback UI language (`ru` or `en`) |
| `MAX_AMOUNT` | `1000000000` | Largest accepted single expense |
| `LOG_LEVEL`, `LOG_JSON` | `INFO`, `false` | `LOG_JSON=true` prints one JSON object per line |

### Switching to PostgreSQL

No code changes needed, only configuration:

```bash
pip install -e ".[postgres]"
# .env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/expenses
alembic upgrade head
```

> The schema avoids SQLite-only features and money is stored as integers, so it is designed to
> behave the same on PostgreSQL. The automated tests and CI run against SQLite only.

## Tests and linting

```bash
pytest                                  # 150+ tests, no network, no Telegram token needed
ruff check . && ruff format --check .   # lint + formatting (also run in CI)
```

The bot handlers are tested end to end: the tests feed real update payloads into the actual
`Dispatcher` and a fake Telegram API, then assert on the replies and on the database.

## Architecture

```
app/
├── core/       config (pydantic-settings) and structured logging
├── db/         ORM models, session factory, repositories (data access only)
├── services/   business logic: parser, categorizer, stats, export, ExpenseService
└── bot/        aiogram layer: handlers, keyboards, middlewares, texts (i18n), views
migrations/     Alembic (async), initial schema + category seed
tests/          unit tests (services, repositories) and handler tests (fake Telegram API)
```

Dependencies point one way: `bot → services → db → core`. The parser, categorizer, and statistics
never import aiogram, so they are plain-Python unit tests.

One message travels like this:

```
Telegram update
  → LoggingMiddleware        (structured log: user, event type, duration)
  → DbSessionMiddleware      (one session + transaction per update: commit or roll back)
  → UserMiddleware           (whitelist, loads/creates the user, builds ExpenseService)
  → handler                  (thin: calls the service, formats the reply)
      → ExpenseService → parse_expense() → KeywordCategorizer → ExpenseRepository
```

### Database schema

| Table | Columns |
|---|---|
| `users` | `id` (Telegram id, PK), `language`, `timezone`, `currency`, `created_at` |
| `categories` | `id`, `slug` (unique), seeded by the first migration |
| `expenses` | `id`, `user_id` → users, `category_id` → categories, `amount_minor`, `currency`, `note`, `created_at` |

`expenses` has a `CHECK (amount_minor > 0)` and an index on `(user_id, created_at)`, which every report query uses.

### Design decisions

- **Money is an integer in minor units** (tiyn), not a float or `Numeric`. Floats round badly, and SQLite turns `Numeric` into a float anyway. Integers behave the same everywhere. The parser uses `Decimal` internally.
- **Timestamps are stored in UTC** (a custom `UTCDateTime` type, because SQLite silently drops timezone info) and converted to the user's timezone only for period boundaries. Otherwise an evening expense lands on the wrong day.
- **Repositories flush but never commit.** The middleware owns the transaction, so each Telegram update is one atomic unit of work.
- **Every expense query is scoped by `user_id`**, so users can never read, change, or delete each other's data, even with a forged callback. Tests cover this.
- **Parsing is strict about ambiguity.** Two numbers in one message are rejected rather than guessed, and `1.500` is read as 1500 (three decimals make no sense for money), because being off by 1000× silently is worse than asking again.
- **Categorizer uses word-start prefix rules** (`аптек` matches `аптека`, `аптеке`, `аптеку`), which handles Russian inflection without a stemming library. When several categories match, the earliest keyword in the text wins.
- **No global state**: the engine, session factory, settings, and routers are created in the composition root (`app/main.py`). aiogram routers can only be attached once, so handler modules expose `build_router()` factories.
- **Category names and emoji live in code**, not in the database, because they are presentation and depend on the user's language. The DB keeps only the stable slug.
- **CSV export neutralises spreadsheet formula injection** (`=HYPERLINK(...)` in a note becomes `'=HYPERLINK(...)`).
- **Long polling, not webhooks**: no public URL needed, ideal for a personal bot. Switching later only touches `main.py`.

## Screenshots

Add your screenshots to [`docs/screenshots/`](docs/screenshots) and reference them here, for example:

<!--
| Adding an expense | Weekly report | Last expenses |
|---|---|---|
| ![add](docs/screenshots/add.png) | ![week](docs/screenshots/week.png) | ![last](docs/screenshots/last.png) |
-->

_Screenshots coming soon._

## Possible next steps

Custom categories per user, editing an expense's amount, budgets and limits, a webhook mode, and charts in reports.
