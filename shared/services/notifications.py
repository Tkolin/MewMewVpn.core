from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

logger = logging.getLogger(__name__)


async def notify_subscription_expiring(bot: Bot, telegram_id: int, balance: Decimal, days_left: int) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="💰 Пополнить", callback_data="balance:topup")]]
    )
    await bot.send_message(
        telegram_id,
        f"⏰ Подписка закончится через {days_left} дн.!\n"
        f"Остаток: {balance}₽. Пополните баланс, чтобы VPN продолжал работать.",
        reply_markup=kb,
    )


async def notify_low_balance(bot: Bot, telegram_id: int, balance: Decimal, days_left: int) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="💰 Пополнить", callback_data="balance:topup")]]
    )
    await bot.send_message(
        telegram_id,
        f"⚠️ Осталось {balance}₽. Хватит на {days_left} дн. Пополните баланс!",
        reply_markup=kb,
    )


async def notify_last_day(bot: Bot, telegram_id: int, balance: Decimal) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="💰 Пополнить сейчас", callback_data="balance:topup")]]
    )
    await bot.send_message(
        telegram_id,
        f"🔴 Завтра VPN отключится! Осталось {balance}₽.",
        reply_markup=kb,
    )


async def notify_vpn_disabled(bot: Bot, telegram_id: int) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="💰 Пополнить", callback_data="balance:topup")]]
    )
    await bot.send_message(
        telegram_id,
        "❌ VPN отключён из-за недостаточного баланса. Пополните баланс для восстановления.",
        reply_markup=kb,
    )


async def notify_vpn_restored(bot: Bot, telegram_id: int, device_limit: int) -> None:
    await bot.send_message(
        telegram_id,
        f"✅ VPN восстановлен! Одновременных устройств: {device_limit}",
    )


async def notify_referral_bonus(bot: Bot, referrer_telegram_id: int, bonus: Decimal) -> None:
    await bot.send_message(
        referrer_telegram_id,
        f"🎉 По вашей ссылке зарегистрировался друг! Вам +{bonus}₽ на баланс",
    )


async def notify_billing_paused(bot: Bot, admin_ids: list[int]) -> None:
    for admin_id in admin_ids:
        try:
            await bot.send_message(admin_id, "⚠️ Списание на паузе. Не забудьте включить!")
        except Exception:
            logger.warning("Failed to notify admin %d about billing pause", admin_id)


async def broadcast_message(
    bot: Bot,
    user_ids: list[int],
    text: str,
    *,
    rate_limit: float = 1 / 30,
) -> tuple[int, int]:
    import asyncio

    sent = 0
    errors = 0
    blocked_ids: list[int] = []
    for uid in user_ids:
        try:
            await bot.send_message(uid, text, parse_mode="Markdown")
            sent += 1
        except Exception as exc:
            errors += 1
            if "bot was blocked" in str(exc).lower() or "user is deactivated" in str(exc).lower():
                blocked_ids.append(uid)
            logger.warning("Broadcast to %d failed: %s", uid, exc)
        await asyncio.sleep(rate_limit)
    return sent, errors
