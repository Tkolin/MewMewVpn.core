from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.handlers import get_all_routers
from bot.middlewares.db import DbSessionMiddleware
from bot.scheduler.jobs import daily_billing_job
from shared.config import settings
from shared.models.base import async_session_factory, engine
from shared.services.marzban import close_all_clients

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Register middleware
    dp.update.middleware(DbSessionMiddleware(async_session_factory))

    # Register routers
    for router in get_all_routers():
        dp.include_router(router)

    # Setup scheduler
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        daily_billing_job,
        "cron",
        hour=settings.billing_hour,
        minute=settings.billing_minute,
        args=[bot],
        id="daily_billing",
        replace_existing=True,
    )
    scheduler.start()

    logger.info("Bot starting...")

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await close_all_clients()
        await engine.dispose()
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
