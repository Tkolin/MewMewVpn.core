from aiogram import Router

from bot.handlers.admin import router as admin_router
from bot.handlers.balance import router as balance_router
from bot.handlers.cabinet import router as cabinet_router
from bot.handlers.connection import router as connection_router
from bot.handlers.payments import router as payments_router
from bot.handlers.referral import router as referral_router
from bot.handlers.start import router as start_router


def get_all_routers() -> list[Router]:
    return [
        start_router,
        cabinet_router,
        balance_router,
        connection_router,
        referral_router,
        admin_router,
        payments_router,
    ]
