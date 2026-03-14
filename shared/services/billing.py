from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.config import settings
from shared.models.billing_log import BillingLog
from shared.models.pending_device_removal import PendingDeviceRemoval
from shared.models.user import User
from shared.services.notifications import (
    notify_last_day,
    notify_low_balance,
    notify_vpn_disabled,
    notify_vpn_restored,
)
from shared.services.remnawave import (
    delete_user_device,
    disable_user,
    enable_user,
    get_user_by_uuid,
    update_device_limit,
)

logger = logging.getLogger(__name__)


@dataclass
class BillingResult:
    charged: int = 0
    insufficient: int = 0
    errors: int = 0
    total_amount: Decimal = field(default_factory=lambda: Decimal("0"))


async def run_daily_billing(session: AsyncSession, bot: object) -> BillingResult:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    result = BillingResult()

    if settings.billing_paused:
        logger.info("Billing paused, skipped")
        return result

    # Process pending device removals before billing
    await process_pending_removals(session)

    today = date.today()
    price = Decimal(str(settings.device_price_per_day))

    # Find users with Remnawave accounts
    stmt = select(User.id).where(User.remnawave_uuid.is_not(None))
    db_result = await session.execute(stmt)
    user_ids = [row[0] for row in db_result.all()]

    for user_id in user_ids:
        try:
            bill_status, amount = await _bill_user(session, bot, user_id, today, price)
            if bill_status == "charged":
                result.charged += 1
                result.total_amount += amount
            elif bill_status == "insufficient":
                result.insufficient += 1
        except Exception:
            logger.exception("Billing failed for user_id=%d", user_id)
            result.errors += 1

    await session.commit()
    return result


async def process_pending_removals(session: AsyncSession) -> None:
    """Process all pending device removals: delete devices and reduce limits."""
    stmt = select(PendingDeviceRemoval)
    db_result = await session.execute(stmt)
    pending_removals = db_result.scalars().all()

    for removal in pending_removals:
        user_stmt = select(User).where(User.id == removal.user_id)
        user_result = await session.execute(user_stmt)
        user = user_result.scalar_one_or_none()
        if not user or not user.remnawave_uuid:
            await session.delete(removal)
            continue

        try:
            # Delete device from Remnawave
            await delete_user_device(removal.hwid, user.remnawave_uuid)
        except Exception:
            logger.exception(
                "Failed to delete device %s for user %d from Remnawave",
                removal.hwid,
                user.id,
            )
            continue

        try:
            # Reduce device limit
            rw_user = await get_user_by_uuid(user.remnawave_uuid)
            current_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
            new_limit = max(1, current_limit - 1)
            if new_limit != current_limit:
                await update_device_limit(user.remnawave_uuid, new_limit)
        except Exception:
            logger.exception("Failed to update device limit for user %d", user.id)

        await session.delete(removal)
        logger.info("Processed pending removal: device %s for user %d", removal.hwid, user.id)

    await session.flush()


async def _bill_user(
    session: AsyncSession,
    bot: object,
    user_id: int,
    today: date,
    price: Decimal,
) -> tuple[str | None, Decimal]:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    # Lock user row for update
    stmt = select(User).where(User.id == user_id).with_for_update()
    result = await session.execute(stmt)
    user = result.scalar_one()

    if not user.remnawave_uuid:
        return None, Decimal("0")

    # Get device limit from Remnawave
    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        logger.exception("Failed to fetch Remnawave user for billing, user_id=%d", user_id)
        return None, Decimal("0")

    if device_limit <= 0:
        return None, Decimal("0")

    charge = Decimal(str(device_limit)) * price
    balance_before = user.balance

    if user.balance >= charge:
        # Sufficient balance — charge
        user.balance -= charge
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=device_limit,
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
        return "charged", charge
    else:
        # Insufficient balance — disable VPN in Remnawave
        billing_log = BillingLog(
            user_id=user_id,
            amount=charge,
            devices_count=device_limit,
            balance_before=balance_before,
            balance_after=user.balance,
            status="insufficient",
            billed_for_date=today,
        )
        session.add(billing_log)

        try:
            await disable_user(user.remnawave_uuid)
        except Exception:
            logger.exception("Failed to disable VPN in Remnawave for user %d", user.id)

        await session.flush()

        try:
            await notify_vpn_disabled(bot, user.telegram_id)
        except Exception:
            logger.warning("Failed to send VPN disabled notification to %d", user.telegram_id)
        return "insufficient", Decimal("0")


async def restore_after_payment(session: AsyncSession, bot: object, user_id: int) -> None:
    from aiogram import Bot

    assert isinstance(bot, Bot)

    stmt = select(User).where(User.id == user_id)
    result = await session.execute(stmt)
    user = result.scalar_one()

    if user.remnawave_uuid:
        try:
            rw_user = await get_user_by_uuid(user.remnawave_uuid)
            device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
            await enable_user(user.remnawave_uuid)
        except Exception:
            logger.exception("Failed to restore VPN for user %d", user.id)
            return

        try:
            await notify_vpn_restored(bot, user.telegram_id, device_limit)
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
