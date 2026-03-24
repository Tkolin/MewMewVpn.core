"""
Симуляция прохождения дня для одного пользователя.

Вызывает весь биллинг-цикл для конкретного user_id:
  1. process_pending_removals — удаление отложенных устройств
  2. _bill_user — списание, обновление expire, нотификации
  3. Логирование результата

Использование:
    python -m scripts.simulate_day <user_id> [--days N] [--dry-run] [--no-notify]

Примеры:
    python -m scripts.simulate_day 42              # 1 день
    python -m scripts.simulate_day 42 --days 5     # 5 дней подряд
    python -m scripts.simulate_day 42 --dry-run    # без записи в БД
    python -m scripts.simulate_day 42 --no-notify  # без отправки уведомлений
"""

from __future__ import annotations

import argparse
import asyncio
import logging
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock

from shared.config import settings
from shared.models.base import async_session_factory
from shared.models.billing_log import BillingLog
from shared.models.pending_device_removal import PendingDeviceRemoval
from shared.models.user import User
from shared.services.billing import _bill_user, process_pending_removals

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("simulate_day")


def make_silent_bot() -> AsyncMock:
    """Бот-заглушка: логирует вызовы вместо отправки сообщений."""
    bot = AsyncMock()

    async def log_send(chat_id, text, **kwargs):
        logger.info("  [NOTIFICATION] -> %s: %s", chat_id, text[:120])

    bot.send_message = AsyncMock(side_effect=log_send)
    return bot


def make_real_bot():
    """Настоящий aiogram Bot для отправки реальных уведомлений."""
    from aiogram import Bot

    return Bot(token=settings.bot_token)


async def simulate_one_day(
    user_id: int,
    sim_date: date,
    *,
    dry_run: bool = False,
    notify: bool = True,
) -> str | None:
    """Прогоняет один цикл биллинга для user_id. Возвращает статус."""
    bot = make_real_bot() if notify else make_silent_bot()

    async with async_session_factory() as session:
        # Проверяем что юзер существует
        from sqlalchemy import select

        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            logger.error("User %d not found", user_id)
            return None
        if not user.remnawave_uuid:
            logger.error("User %d has no Remnawave account", user_id)
            return None

        logger.info("=== Day %s for user %d (@%s) ===", sim_date, user.id, user.username)
        logger.info("  Balance before: %.2f₽", user.balance)

        # 1) Pending removals (только для этого юзера)
        pending_stmt = select(PendingDeviceRemoval).where(PendingDeviceRemoval.user_id == user_id)
        pending_result = await session.execute(pending_stmt)
        pending = pending_result.scalars().all()
        if pending:
            logger.info("  Pending device removals: %d", len(pending))
            await process_pending_removals(session)
        else:
            logger.info("  No pending device removals")

        # 2) Bill user
        price = Decimal(str(settings.device_price_per_day))
        try:
            status, amount = await _bill_user(session, bot, user_id, sim_date, price)
        except Exception:
            logger.exception("  Billing failed!")
            await session.rollback()
            return None

        # Re-read user after billing
        await session.refresh(user)

        if status == "charged":
            logger.info("  CHARGED: %.2f₽", amount)
        elif status == "insufficient":
            logger.info("  INSUFFICIENT: balance %.2f₽ < charge needed", user.balance)
        else:
            logger.info("  SKIPPED (no billing needed)")

        logger.info("  Balance after:  %.2f₽", user.balance)

        # Последний billing log
        log_stmt = select(BillingLog).where(BillingLog.user_id == user_id).order_by(BillingLog.id.desc()).limit(1)
        log_result = await session.execute(log_stmt)
        last_log = log_result.scalar_one_or_none()
        if last_log:
            logger.info(
                "  BillingLog: status=%s, amount=%.2f, devices=%d, date=%s",
                last_log.status,
                last_log.amount,
                last_log.devices_count,
                last_log.billed_for_date,
            )

        if dry_run:
            logger.info("  [DRY RUN] Rolling back all changes")
            await session.rollback()
        else:
            await session.commit()
            logger.info("  Committed to DB")

        # Закрываем сессию бота
        if notify and hasattr(bot, "session"):
            await bot.session.close()

        return status


async def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate billing day(s) for a user")
    parser.add_argument("user_id", type=int, help="ID пользователя в БД")
    parser.add_argument("--days", type=int, default=1, help="Сколько дней симулировать (default: 1)")
    parser.add_argument("--dry-run", action="store_true", help="Не сохранять изменения в БД")
    parser.add_argument("--no-notify", action="store_true", help="Не отправлять уведомления в Telegram")
    args = parser.parse_args()

    logger.info(
        "Simulating %d day(s) for user_id=%d (dry_run=%s, notify=%s)",
        args.days,
        args.user_id,
        args.dry_run,
        not args.no_notify,
    )

    start_date = date.today()
    results = []

    for i in range(args.days):
        sim_date = start_date + timedelta(days=i)
        status = await simulate_one_day(
            args.user_id,
            sim_date,
            dry_run=args.dry_run,
            notify=not args.no_notify,
        )
        results.append((sim_date, status))
        if status is None:
            logger.error("Stopping: billing returned None")
            break

    # Summary
    logger.info("")
    logger.info("=== SUMMARY ===")
    for sim_date, status in results:
        logger.info("  %s: %s", sim_date, status or "ERROR/SKIPPED")

    charged = sum(1 for _, s in results if s == "charged")
    insufficient = sum(1 for _, s in results if s == "insufficient")
    logger.info("  Charged: %d / Insufficient: %d / Total: %d", charged, insufficient, len(results))


if __name__ == "__main__":
    asyncio.run(main())
