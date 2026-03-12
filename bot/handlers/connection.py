from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import (
    MenuCB,
    back_button,
    ip_limit_kb,
    topup_button,
)
from bot.utils.qr import generate_qr_bytes
from shared.config import settings
from shared.models.user import User
from shared.services.remnawave import build_subscription_url, update_device_limit

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(F.action == "connection"))
async def show_connection(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    if not user.remnawave_uuid:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "🌍 Подключение отсутствует. Напишите /start чтобы создать.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button()]]),
        )
        await callback.answer()
        return

    text = "🔑 Ваше подключение:\n\n"

    full_sub_url: str | None = None
    if user.short_uuid:
        full_sub_url = build_subscription_url(user.short_uuid)
        text += f"📋 Ссылка подписки:\n`{full_sub_url}`\n\n"

    text += f"📱 Одновременных устройств: {user.ip_limit}\n"
    text += "📱 Скачайте: Hiddify (Android/iOS) или v2rayNG (Android)"

    await callback.answer()

    kb_buttons = []
    if full_sub_url:
        hiddify_url = f"hiddify://import/{full_sub_url}"
        kb_buttons.append([InlineKeyboardButton(text="📲 Открыть в Hiddify", url=hiddify_url)])
    kb_buttons.append([back_button()])

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_buttons),
        parse_mode="Markdown",
    )

    # Send QR code with subscription URL
    if full_sub_url:
        try:
            qr_bytes = generate_qr_bytes(full_sub_url)
            await callback.message.answer_photo(  # type: ignore[union-attr]
                BufferedInputFile(qr_bytes, filename="vpn_qr.png"),
                caption="QR-код для подключения",
            )
        except Exception:
            logger.warning("Failed to generate QR code for user %d", user.id)


@router.callback_query(MenuCB.filter(F.action == "ip_limit"))
async def show_ip_limit(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    daily_charge = user.ip_limit * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 999

    text = (
        f"📱 Одновременных устройств: {user.ip_limit}\n💸 Расход: {daily_charge}₽/день\n📅 Хватит на: {days_left} дней"
    )

    await callback.message.edit_text(text, reply_markup=ip_limit_kb())  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(MenuCB.filter(F.action == "add_ip"))
async def add_ip(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    if user.balance < Decimal(str(settings.device_price_per_day)):
        await callback.message.edit_text(  # type: ignore[union-attr]
            f"Недостаточно средств. Нужно минимум {settings.device_price_per_day}₽.",
            reply_markup=topup_button(),
        )
        await callback.answer()
        return

    if not user.remnawave_uuid:
        await callback.answer("Сначала создайте подключение через /start", show_alert=True)
        return

    new_limit = user.ip_limit + 1

    try:
        await update_device_limit(user.remnawave_uuid, new_limit)
    except Exception:
        logger.exception("Failed to update device limit in Remnawave")
        await callback.answer("Ошибка VPN-сервера. Попробуйте позже.", show_alert=True)
        return

    user.ip_limit = new_limit
    await session.flush()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"✅ Добавлено! Одновременных устройств: {new_limit}",
        reply_markup=ip_limit_kb(),
    )
    await callback.answer()


@router.callback_query(MenuCB.filter(F.action == "remove_ip"))
async def remove_ip(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    if user.ip_limit <= 1:
        await callback.answer("Минимум 1 устройство.", show_alert=True)
        return

    new_limit = user.ip_limit - 1

    try:
        await update_device_limit(user.remnawave_uuid, new_limit)
    except Exception:
        logger.exception("Failed to update device limit in Remnawave")
        await callback.answer("Ошибка VPN-сервера. Попробуйте позже.", show_alert=True)
        return

    user.ip_limit = new_limit
    await session.flush()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Убрано. Одновременных устройств: {new_limit}",
        reply_markup=ip_limit_kb(),
    )
    await callback.answer()
