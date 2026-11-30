"""Handler routers. Order matters: specific commands first, free-text catch-all last."""

from aiogram import Router

from app.bot.handlers import add_expense, history, reports, start


def build_router() -> Router:
    """Assemble the root router from all handler modules."""
    router = Router(name="root")
    router.include_router(start.build_router())
    router.include_router(reports.build_router())
    router.include_router(history.build_router())
    router.include_router(add_expense.build_router())
    router.include_router(add_expense.build_fallback_router())  # keep last
    return router
