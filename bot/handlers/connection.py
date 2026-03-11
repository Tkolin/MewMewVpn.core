from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup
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
from shared.services.marzban import get_default_client

router = Router()
logger = logging.getLogger(__name__)


def _build_full_sub_url(subscription_url: str) -> str:
    return settings.marzban_default_url.rstrip("/") + subscription_url


@router.callback_query(MenuCB.filter(F.action == "connection"))
async def show_connection(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    if not user.marzban_username:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "🌍 Подключение отсутствует. Напишите /start чтобы создать.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button()]]),
        )
        await callback.answer()
        return

    # Refresh links from Marzban
    client = get_default_client()
    try:
        marzban_data = await client.get_user(user.marzban_username)
        links = marzban_data.get("links", [])
        if links:
            user.vless_link = links[0]
        sub_url = marzban_data.get("subscription_url")
        if sub_url:
            user.subscription_url = sub_url
        await session.flush()
    except Exception:
        logger.warning("Failed to refresh links from Marzban for %s", user.marzban_username)

    text = "🔑 Ваше подключение:\n\n"

    if user.subscription_url:
        full_sub_url = _build_full_sub_url(user.subscription_url)
        text += f"📋 Subscription URL:\n`{full_sub_url}`\n\n"

    if user.vless_link:
        text += f"VLESS:\n`{user.vless_link}`\n\n"

    text += f"📱 Одновременных IP: {user.ip_limit}\n"
    text += "📱 Скачайте: Hiddify (Android/iOS) или v2rayNG (Android)"

    await callback.answer()

    kb_buttons = []
    if user.subscription_url:
        full_sub_url = _build_full_sub_url(user.subscription_url)
        hiddify_url = f"hiddify://import/{full_sub_url}"
        from aiogram.types import InlineKeyboardButton

        kb_buttons.append([InlineKeyboardButton(text="📲 Открыть в Hiddify", url=hiddify_url)])
    kb_buttons.append([back_button()])

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_buttons),
        parse_mode="Markdown",
    )

    # Send QR code
    if user.vless_link:
        try:
            qr_bytes = generate_qr_bytes(user.vless_link)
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

    text = f"📱 Одновременных IP: {user.ip_limit}\n💸 Расход: {daily_charge}₽/день\n📅 Хватит на: {days_left} дней"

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

    if not user.marzban_username:
        await callback.answer("Сначала создайте подключение через /start", show_alert=True)
        return

    new_limit = user.ip_limit + 1
    client = get_default_client()

    try:
        await client.set_ip_limit(user.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        await callback.answer("Ошибка Marzban. Попробуйте позже.", show_alert=True)
        return

    user.ip_limit = new_limit
    await session.flush()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"✅ Добавлено! Одновременных IP: {new_limit}",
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
        await callback.answer("Минимум 1 IP.", show_alert=True)
        return

    new_limit = user.ip_limit - 1
    client = get_default_client()

    try:
        await client.set_ip_limit(user.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        await callback.answer("Ошибка Marzban. Попробуйте позже.", show_alert=True)
        return

    user.ip_limit = new_limit
    await session.flush()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Убрано. Одновременных IP: {new_limit}",
        reply_markup=ip_limit_kb(),
    )
    await callback.answer()
