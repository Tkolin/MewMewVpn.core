from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.models.billing_log import BillingLog
from bot.models.device import Device
from bot.models.user import User
from bot.services.marzban import get_marzban_client
from bot.services.notifications import (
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

    # Find users with active devices (ip_limit > 0)
    stmt = (
        select(User.id)
        .join(Device, Device.user_id == User.id)
        .where(Device.ip_limit > 0)
        .group_by(User.id)
    )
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

    # Calculate total devices
    device_stmt = select(Device).where(Device.user_id == user_id, Device.ip_limit > 0)
    device_result = await session.execute(device_stmt)
    devices = list(device_result.scalars().all())

    total_ip_limit = sum(d.ip_limit for d in devices)
    if total_ip_limit == 0:
        return

    charge = Decimal(str(total_ip_limit)) * price
    balance_before = user.balance

    if user.balance >= charge:
        # Sufficient balance — charge
        user.balance -= charge
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=total_ip_limit,
            balance_before=balance_before,
            balance_after=user.balance,
            status="charged",
            billed_for_date=today,
        )
        session.add(billing_log)
        await session.flush()

        # Check if low balance notification needed
        daily_charge = charge
        if daily_charge > 0:
            days_left = int(user.balance / daily_charge)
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
        # Insufficient balance — disable all devices
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=total_ip_limit,
            balance_before=balance_before,
            balance_after=user.balance,
            status="insufficient",
            billed_for_date=today,
        )
        session.add(billing_log)

        for device in devices:
            from bot.models.location import Location

            loc_result = await session.execute(
                select(Location).where(Location.id == device.location_id)
            )
            location = loc_result.scalar_one()

            try:
                client = get_marzban_client(
                    location.marzban_url,
                    location.marzban_username,
                    location.marzban_password,
                )
                await client.set_ip_limit(device.marzban_username, 0)
            except Exception:
                logger.exception(
                    "Failed to set ip_limit=0 in Marzban for device %d", device.id
                )

        await session.flush()

        try:
            await notify_vpn_disabled(bot, user.telegram_id)
        except Exception:
            logger.warning("Failed to send VPN disabled notification to %d", user.telegram_id)


async def restore_devices_after_payment(session: AsyncSession, bot: object, user_id: int) -> None:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    device_stmt = select(Device).where(Device.user_id == user_id, Device.ip_limit > 0)
    result = await session.execute(device_stmt)
    devices = list(result.scalars().all())

    # Find devices that are stored with ip_limit > 0 in DB but might be 0 in Marzban
    all_device_stmt = select(Device).where(Device.user_id == user_id)
    all_result = await session.execute(all_device_stmt)
    all_devices = list(all_result.scalars().all())

    restored_count = 0
    for device in all_devices:
        if device.ip_limit > 0:
            from bot.models.location import Location

            loc_result = await session.execute(
                select(Location).where(Location.id == device.location_id)
            )
            location = loc_result.scalar_one()
            try:
                client = get_marzban_client(
                    location.marzban_url,
                    location.marzban_username,
                    location.marzban_password,
                )
                await client.set_ip_limit(device.marzban_username, device.ip_limit)
                restored_count += device.ip_limit
            except Exception:
                logger.exception("Failed to restore ip_limit for device %d", device.id)

    if restored_count > 0:
        user_stmt = select(User).where(User.id == user_id)
        user_result = await session.execute(user_stmt)
        user = user_result.scalar_one()
        try:
            await notify_vpn_restored(bot, user.telegram_id, restored_count)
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

    from bot.models.referral import ReferralReward
    from bot.services.notifications import notify_referral_bonus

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
    await restore_devices_after_payment(session, bot, user_id)
