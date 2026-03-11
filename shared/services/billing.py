from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config import settings
from shared.models.billing_log import BillingLog
from shared.models.user import User
from shared.services.marzban import get_default_client
from shared.services.notifications import (
    notify_last_day,
    notify_low_balance,
    notify_vpn_disabled,
    notify_vpn_restored,
)

logger = logging.getLogger(__name__)


async def run_daily_billing(session: AsyncSession, bot: object) -> None:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    if settings.billing_paused:
        logger.info("Billing paused, skipped")
        return

    today = date.today()
    price = Decimal(str(settings.device_price_per_day))

    # Find users with active VPN (ip_limit > 0)
    stmt = select(User.id).where(User.ip_limit > 0)
    result = await session.execute(stmt)
    user_ids = [row[0] for row in result.all()]

    for user_id in user_ids:
        try:
            await _bill_user(session, bot, user_id, today, price)
        except Exception:
            logger.exception("Billing failed for user_id=%d", user_id)

    await session.commit()


async def _bill_user(
    session: AsyncSession,
    bot: object,
    user_id: int,
    today: date,
    price: Decimal,
) -> None:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    # Lock user row for update
    stmt = select(User).where(User.id == user_id).with_for_update()
    result = await session.execute(stmt)
    user = result.scalar_one()

    if user.ip_limit <= 0:
        return

    charge = Decimal(str(user.ip_limit)) * price
    balance_before = user.balance

    if user.balance >= charge:
        # Sufficient balance — charge
        user.balance -= charge
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=user.ip_limit,
            balance_before=balance_before,
            balance_after=user.balance,
            status="charged",
            billed_for_date=today,
        )
        session.add(billing_log)
        await session.flush()

        # Check if low balance notification needed
        days_left = int(user.balance / charge)
        if 1 < days_left <= 3:
            try:
                await notify_low_balance(bot, user.telegram_id, user.balance, days_left)
            except Exception:
                logger.warning("Failed to send low balance notification to %d", user.telegram_id)
        elif days_left <= 1 and user.balance > 0:
            try:
                await notify_last_day(bot, user.telegram_id, user.balance)
            except Exception:
                logger.warning("Failed to send last day notification to %d", user.telegram_id)
    else:
        # Insufficient balance — disable VPN in Marzban
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=user.ip_limit,
            balance_before=balance_before,
            balance_after=user.balance,
            status="insufficient",
            billed_for_date=today,
        )
        session.add(billing_log)

        if user.marzban_username:
            try:
                client = get_default_client()
                await client.set_ip_limit(user.marzban_username, 0)
            except Exception:
                logger.exception("Failed to set ip_limit=0 in Marzban for user %d", user.id)

        await session.flush()

        try:
            await notify_vpn_disabled(bot, user.telegram_id)
        except Exception:
            logger.warning("Failed to send VPN disabled notification to %d", user.telegram_id)


async def restore_after_payment(session: AsyncSession, bot: object, user_id: int) -> None:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    stmt = select(User).where(User.id == user_id)
    result = await session.execute(stmt)
    user = result.scalar_one()

    if user.ip_limit > 0 and user.marzban_username:
        try:
            client = get_default_client()
            await client.set_ip_limit(user.marzban_username, user.ip_limit)
        except Exception:
            logger.exception("Failed to restore ip_limit for user %d", user.id)
            return

        try:
            await notify_vpn_restored(bot, user.telegram_id, user.ip_limit)
        except Exception:
            logger.warning("Failed to send VPN restored notification to %d", user.telegram_id)


async def process_successful_payment(
    session: AsyncSession,
    bot: object,
    user_id: int,
    amount: Decimal,
    payment_id: int,
) -> None:
    from aiogram import Bot

    from shared.models.referral import ReferralReward
    from shared.services.notifications import notify_referral_bonus

    assert isinstance(bot, Bot)

    # Credit balance
    stmt = select(User).where(User.id == user_id).with_for_update()
    result = await session.execute(stmt)
    user = result.scalar_one()
    user.balance += amount
    await session.flush()

    # Referral bonus
    if user.referrer_id:
        referrer_stmt = select(User).where(User.id == user.referrer_id).with_for_update()
        referrer_result = await session.execute(referrer_stmt)
        referrer = referrer_result.scalar_one()

        bonus = amount * user.referral_percent / Decimal("100")
        referrer.balance += bonus

        reward = ReferralReward(
            referrer_id=referrer.id,
            referred_id=user.id,
            payment_id=payment_id,
            amount=bonus,
            percent_applied=user.referral_percent,
        )
        session.add(reward)
        await session.flush()

        try:
            await notify_referral_bonus(bot, referrer.telegram_id, bonus)
        except Exception:
            logger.warning("Failed to notify referrer %d about bonus", referrer.telegram_id)

    # Restore VPN if needed
    await restore_after_payment(session, bot, user_id)
