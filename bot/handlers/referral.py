from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Router
from aiogram.types import CallbackQuery
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import MenuCB, back_button
from bot.models.referral import ReferralReward
from bot.models.user import User

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(lambda c: c.action == "referral"))
async def show_referral(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    # Referral count
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    ref_count = ref_count_result.scalar()

    # Total earned
    ref_earned_stmt = select(func.coalesce(func.sum(ReferralReward.amount), Decimal("0"))).where(
        ReferralReward.referrer_id == user.id
    )
    ref_earned_result = await session.execute(ref_earned_stmt)
    ref_earned = ref_earned_result.scalar()

    bot_info = await callback.bot.me()  # type: ignore[union-attr]
    bot_username = bot_info.username

    text = (
        f"🤝 Реферальная программа\n\n"
        f"Ваша ссылка:\n`t.me/{bot_username}?start=ref_{telegram_id}`\n\n"
        f"Приглашено: {ref_count} человек\n"
        f"Заработано всего: {ref_earned}₽\n"
        f"Ваш кэшбек: {user.referral_percent}% от пополнений рефералов"
    )

    from aiogram.types import InlineKeyboardMarkup

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button("cabinet")]]),
        parse_mode="Markdown",
    )
    await callback.answer()
