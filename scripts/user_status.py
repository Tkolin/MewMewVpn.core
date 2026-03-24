"""
Показывает текущий статус пользователя: баланс, устройства, биллинг-логи.

Использование:
    python -m scripts.user_status <user_id>
"""

from __future__ import annotations

import argparse
import asyncio
import logging
from decimal import Decimal

from sqlalchemy import func, select

from shared.config import settings
from shared.models.base import async_session_factory
from shared.models.billing_log import BillingLog
from shared.models.pending_device_removal import PendingDeviceRemoval
from shared.models.user import User

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("user_status")


async def show_status(user_id: int) -> None:
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            logger.error("User %d not found", user_id)
            return

        price = Decimal(str(settings.device_price_per_day))

        logger.info("╔══════════════════════════════════════╗")
        logger.info("║        USER STATUS                   ║")
        logger.info("╠══════════════════════════════════════╣")
        logger.info("║ ID:           %s", user.id)
        logger.info("║ Telegram:     %s (@%s)", user.telegram_id, user.username)
        logger.info("║ Balance:      %.2f₽", user.balance)
        logger.info("║ Active:       %s", user.is_active)
        logger.info("║ Remnawave:    %s", user.remnawave_uuid or "—")
        logger.info("║ Created:      %s", user.created_at)

        # Remnawave info
        if user.remnawave_uuid:
            try:
                from shared.services.remnawave import get_user_by_uuid

                rw = await get_user_by_uuid(user.remnawave_uuid)
                device_limit = getattr(rw, "hwid_device_limit", "?")
                expire = getattr(rw, "expire_at", "?")
                status = getattr(rw, "status", "?")
                logger.info("║")
                logger.info("║ ── Remnawave ──")
                logger.info("║ Status:       %s", status)
                logger.info("║ Devices:      %s", device_limit)
                logger.info("║ Expires:      %s", expire)

                daily_charge = Decimal(str(device_limit or 1)) * price
                if daily_charge > 0:
                    days_left = int(user.balance / daily_charge)
                    logger.info("║ Days left:    %d (at %.2f₽/day)", days_left, daily_charge)
            except Exception as e:
                logger.info("║ Remnawave:    ERROR: %s", e)

        # Pending removals
        pending_stmt = select(func.count()).where(PendingDeviceRemoval.user_id == user_id)
        pending_count = (await session.execute(pending_stmt)).scalar() or 0
        if pending_count:
            logger.info("║")
            logger.info("║ Pending removals: %d", pending_count)

        # Last 5 billing logs
        logs_stmt = (
            select(BillingLog).where(BillingLog.user_id == user_id).order_by(BillingLog.billed_for_date.desc()).limit(5)
        )
        logs_result = await session.execute(logs_stmt)
        logs = logs_result.scalars().all()
        if logs:
            logger.info("║")
            logger.info("║ ── Last billing logs ──")
            for log in logs:
                logger.info(
                    "║ %s  %s  %.2f₽  devices=%d  %.2f→%.2f₽",
                    log.billed_for_date,
                    log.status.upper().ljust(12),
                    log.amount,
                    log.devices_count,
                    log.balance_before,
                    log.balance_after,
                )

        logger.info("╚══════════════════════════════════════╝")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Show user billing status")
    parser.add_argument("user_id", type=int, help="ID пользователя в БД")
    args = parser.parse_args()
    await show_status(args.user_id)


if __name__ == "__main__":
    asyncio.run(main())
