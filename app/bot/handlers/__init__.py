"""Handler routers. Order matters: specific commands first, free-text catch-all last."""

from aiogram import Router

from app.bot.handlers import start


def build_router() -> Router:
    """Assemble the root router from all handler modules."""
    router = Router(name="root")
    router.include_router(start.build_router())
    return router
