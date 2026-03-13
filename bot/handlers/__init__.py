from aiogram import Router

from bot.handlers.admin import router as admin_router
from bot.handlers.payments import router as payments_router
from bot.handlers.start import router as start_router


def get_all_routers() -> list[Router]:
    return [
        start_router,
        admin_router,
        payments_router,
    ]
