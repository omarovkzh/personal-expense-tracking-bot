FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencies + the app package (the postgres extra keeps switching databases a config change).
COPY pyproject.toml README.md ./
COPY app ./app
RUN pip install ".[postgres]"

# Migrations are run at container start, they are not part of the installed package.
COPY alembic.ini ./
COPY migrations ./migrations

# Run as an unprivileged user; /app/data is where the SQLite file lives (mount a volume there).
RUN useradd --create-home --uid 1000 bot && mkdir -p /app/data && chown -R bot:bot /app/data
USER bot
ENV DATABASE_URL=sqlite+aiosqlite:////app/data/expenses.db
VOLUME ["/app/data"]

# `exec` makes the bot PID 1's replacement so `docker stop` (SIGTERM) shuts it down cleanly.
CMD ["sh", "-c", "alembic upgrade head && exec python -m app.main"]
