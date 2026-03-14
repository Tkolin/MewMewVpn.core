from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import MenuCB, cabinet_kb
from shared.config import settings
from shared.models.referral import ReferralReward
from shared.models.user import User
from shared.services.remnawave import get_user_by_uuid

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(F.action == "cabinet"))
async def show_cabinet(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    device_limit = 1
    if user.remnawave_uuid:
        try:
            rw_user = await get_user_by_uuid(user.remnawave_uuid)
            device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
        except Exception:
            pass

    daily_charge = device_limit * settings.device_price_per_day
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
        f"📱 Одновременных устройств: {device_limit}\n"
        f"💸 Расход: {daily_charge}₽/день\n"
        f"📅 Хватит на: {days_left} дней\n"
        f"🤝 Рефералов: {ref_count}\n"
        f"💎 Заработано на рефералах: {ref_earned}₽"
    )

    await callback.message.edit_text(text, reply_markup=cabinet_kb())  # type: ignore[union-attr]
    await callback.answer()
