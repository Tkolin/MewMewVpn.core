from __future__ import annotations

import logging

from aiogram import Bot

from bot.config import settings
from bot.models.base import async_session_factory
from bot.services.billing import run_daily_billing

logger = logging.getLogger(__name__)


async def daily_billing_job(bot: Bot) -> None:
    logger.info("Starting daily billing job")
    async with async_session_factory() as session:
        try:
            await run_daily_billing(session, bot)
            await session.commit()
            logger.info("Daily billing job completed")
        except Exception:
            await session.rollback()
            logger.exception("Daily billing job failed")
