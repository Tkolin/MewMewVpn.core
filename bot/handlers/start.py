from __future__ import annotations

import logging
import random
import string
from decimal import Decimal

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import MenuCB, main_menu_kb
from shared.config import settings
from shared.models.referral import ReferralReward
from shared.models.user import User
from shared.services.billing import calc_expire_at
from shared.services.notifications import notify_referral_bonus
from shared.services.remnawave import create_vpn_user

router = Router()
logger = logging.getLogger(__name__)

FAQ_TEXT = (
    "❓ <b>Часто задаваемые вопросы</b>\n\n"
    "📌 <b>Как подключиться?</b>\n"
    "Откройте «Личный кабинет» → следуйте инструкции по установке.\n\n"
    "📌 <b>VPN не работает / медленный</b>\n"
    "Попробуйте сменить локацию в личном кабинете. "
    "Если не помогло — напишите в поддержку.\n\n"
    "📌 <b>Как пополнить баланс?</b>\n"
    "Откройте «Личный кабинет» → раздел пополнения.\n\n"
    "📌 <b>Поддержка</b>\n"
    "Напишите нам: @MewMewVpnHelp"
)


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    telegram_id = message.from_user.id  # type: ignore[union-attr]

    # Check if user exists
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        # Parse referral deep link
        referrer_id: int | None = None
        referrer: User | None = None
        args = message.text.split() if message.text else []  # type: ignore[union-attr]
        if len(args) > 1 and args[1].startswith("ref_"):
            try:
                ref_telegram_id = int(args[1].removeprefix("ref_"))
                ref_stmt = select(User).where(User.telegram_id == ref_telegram_id)
                ref_result = await session.execute(ref_stmt)
                referrer = ref_result.scalar_one_or_none()
                if referrer:
                    referrer_id = referrer.id
            except ValueError:
                pass

        user = User(
            telegram_id=telegram_id,
            username=message.from_user.username,  # type: ignore[union-attr]
            first_name=message.from_user.first_name,  # type: ignore[union-attr]
            balance=Decimal("50"),
            referrer_id=referrer_id,
            referral_reward=Decimal(str(settings.referral_reward)),
        )
        session.add(user)
        await session.flush()
        logger.info("New user registered: telegram_id=%d, referrer_id=%s, balance=50₽", telegram_id, referrer_id)

        # Credit referral bonus to referrer
        if referrer_id and referrer:
            bonus = referrer.referral_reward
            referrer.balance += bonus
            reward = ReferralReward(
                referrer_id=referrer.id,
                referred_id=user.id,
                amount=bonus,
            )
            session.add(reward)
            await session.flush()
            try:
                await notify_referral_bonus(message.bot, referrer.telegram_id, bonus)  # type: ignore[arg-type]
            except Exception:
                logger.warning("Failed to notify referrer %d about bonus", referrer.telegram_id)

        # Auto-create Remnawave user with 1 device
        suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
        rw_username = f"tg{telegram_id}_{suffix}"
        try:
            price = Decimal(str(settings.device_price_per_day))
            initial_expire = calc_expire_at(user.balance, price)
            rw_uuid, short_uuid, _sub_url = await create_vpn_user(
                rw_username,
                hwid_device_limit=1,
                telegram_id=telegram_id,
                tg_username=message.from_user.username,  # type: ignore[union-attr]
                expire_at=initial_expire,
            )
            user.remnawave_username = rw_username
            user.remnawave_uuid = str(rw_uuid)
            user.short_uuid = str(short_uuid)
            await session.flush()
            logger.info("Auto-created Remnawave user for user %d", user.id)
        except Exception:
            logger.exception("Failed to auto-create Remnawave user for user %d", user.id)

    first_name = message.from_user.first_name  # type: ignore[union-attr]
    text = f"👋 Привет, {first_name}!\n\nДобро пожаловать в Мяу VPN."
    await message.answer(text, reply_markup=main_menu_kb(settings.webapp_url))


@router.callback_query(MenuCB.filter(F.action == "main"))
async def back_to_main(callback: CallbackQuery) -> None:
    text = "📋 Главное меню"
    if callback.message and callback.message.photo:  # type: ignore[union-attr]
        await callback.message.delete()  # type: ignore[union-attr]
        await callback.message.answer(text, reply_markup=main_menu_kb(settings.webapp_url))  # type: ignore[union-attr]
    else:
        await callback.message.edit_text(text, reply_markup=main_menu_kb(settings.webapp_url))  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(MenuCB.filter(F.action == "faq"))
async def show_faq(callback: CallbackQuery) -> None:
    await callback.message.edit_text(  # type: ignore[union-attr]
        FAQ_TEXT,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="main").pack())]]
        ),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(MenuCB.filter(F.action == "referral"))
async def show_referral(callback: CallbackQuery) -> None:
    telegram_id = callback.from_user.id
    bot_info = await callback.bot.me()  # type: ignore[union-attr]
    bot_username = bot_info.username

    text = (
        f"🤜🤛 Отправьте другу ссылку:\n\n"
        f"https://t.me/{bot_username}?start=ref_{telegram_id}\n\n"
        f"Когда ваш друг создаст аккаунт, "
        f"вы получите 50₽ на баланс в сервисе Мяу VPN!"
    )

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action="main").pack())]]
        ),
    )
    await callback.answer()
