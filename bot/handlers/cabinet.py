from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Router
from aiogram.types import CallbackQuery
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import MenuCB, cabinet_kb
from bot.models.billing_log import BillingLog
from bot.models.device import Device
from bot.models.referral import ReferralReward
from bot.models.user import User

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(lambda c: c.action == "cabinet"))
async def show_cabinet(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    # Calculate total devices
    device_stmt = select(func.coalesce(func.sum(Device.ip_limit), 0)).where(
        Device.user_id == user.id
    )
    device_result = await session.execute(device_stmt)
    total_devices = int(device_result.scalar())

    # Get device breakdown by location
    loc_stmt = (
        select(Device)
        .where(Device.user_id == user.id, Device.ip_limit > 0)
    )
    loc_result = await session.execute(loc_stmt)
    active_devices = list(loc_result.scalars().all())

    device_info = ""
    for d in active_devices:
        loc = d.location
        if loc:
            device_info += f"{loc.flag}×{d.ip_limit} "

    daily_charge = total_devices * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 999

    # Referral stats
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    ref_count = ref_count_result.scalar()

    ref_earned_stmt = select(func.coalesce(func.sum(ReferralReward.amount), 0)).where(
        ReferralReward.referrer_id == user.id
    )
    ref_earned_result = await session.execute(ref_earned_stmt)
    ref_earned = ref_earned_result.scalar()

    text = (
        f"👤 ID: {user.telegram_id}\n"
        f"💰 Баланс: {user.balance}₽\n"
        f"📱 Устройств: {total_devices} ({device_info.strip()})\n"
        f"💸 Расход: {daily_charge}₽/день\n"
        f"📅 Хватит на: {days_left} дней\n"
        f"🤝 Рефералов: {ref_count}\n"
        f"💎 Заработано на рефералах: {ref_earned}₽"
    )

    await callback.message.edit_text(text, reply_markup=cabinet_kb())  # type: ignore[union-attr]
    await callback.answer()
