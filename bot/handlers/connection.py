from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import (
    MenuCB,
    back_button,
)
from bot.utils.qr import generate_qr_bytes
from shared.models.user import User
from shared.services.remnawave import build_subscription_url, get_user_by_uuid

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

    # Get device limit from Remnawave
    device_limit = 1
    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        pass

    text += f"📱 Одновременных устройств: {device_limit}\n"
    text += "📱 Скачайте: Hiddify (Android/iOS) или v2rayNG (Android)"

    await callback.answer()

    kb_buttons = []
    if full_sub_url:
        hiddify_url = full_sub_url
        kb_buttons.append([InlineKeyboardButton(text="📲 Ссылка подключения", url=hiddify_url)])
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
                caption="QR-код для подключения\nОтсканируйте в приложении Hiddify",
            )
        except Exception:
            logger.warning("Failed to generate QR code for user %d", user.id)
