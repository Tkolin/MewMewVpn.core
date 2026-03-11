from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import BufferedInputFile, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import (
    LocationCB,
    MenuCB,
    connection_device_kb,
    locations_kb,
)
from bot.models.device import Device
from bot.models.location import Location
from bot.models.user import User
from bot.services.marzban import get_marzban_client
from bot.utils.qr import generate_qr_bytes

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(lambda c: c.action == "connection"))
async def show_connection(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    device_stmt = select(Device).where(Device.user_id == user.id)
    device_result = await session.execute(device_stmt)
    devices = list(device_result.scalars().all())

    if not devices:
        # No devices — show available locations to create first connection
        loc_stmt = select(Location).where(Location.is_available.is_(True))
        loc_result = await session.execute(loc_stmt)
        locs = list(loc_result.scalars().all())

        loc_data = [(l.id, l.name, l.flag) for l in locs]
        await callback.message.edit_text(  # type: ignore[union-attr]
            "🌍 У вас нет подключений.\nВыберите локацию для первого подключения:",
            reply_markup=locations_kb(loc_data, for_connection=True),
        )
    else:
        # Has devices — show list with keys
        device_data = []
        for d in devices:
            loc = d.location
            if loc:
                device_data.append((loc.id, loc.name, loc.flag, d.ip_limit))

        await callback.message.edit_text(  # type: ignore[union-attr]
            "🌍 Ваши подключения\n\nВыберите локацию для получения ключа:",
            reply_markup=connection_device_kb(device_data),
        )
    await callback.answer()


@router.callback_query(LocationCB.filter(lambda c: c.action == "connect"))
async def create_connection(
    callback: CallbackQuery, callback_data: LocationCB, session: AsyncSession
) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    location_id = callback_data.location_id

    # Check if already connected to this location
    existing_stmt = select(Device).where(
        Device.user_id == user.id, Device.location_id == location_id
    )
    existing_result = await session.execute(existing_stmt)
    if existing_result.scalar_one_or_none():
        await callback.answer("У вас уже есть подключение к этой локации.", show_alert=True)
        return

    loc_stmt = select(Location).where(Location.id == location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one_or_none()
    if not location:
        await callback.answer("Локация не найдена.", show_alert=True)
        return

    marzban_username = f"u{user.id}_{location_id}"
    client = get_marzban_client(
        location.marzban_url, location.marzban_username, location.marzban_password
    )

    try:
        marzban_user = await client.create_user(marzban_username, ip_limit=0)
    except Exception:
        logger.exception("Failed to create Marzban user %s", marzban_username)
        await callback.answer("Ошибка создания подключения. Попробуйте позже.", show_alert=True)
        return

    # Get links
    links = marzban_user.get("links", [])
    vless_link = links[0] if links else None
    subscription_url = marzban_user.get("subscription_url")

    device = Device(
        user_id=user.id,
        location_id=location_id,
        marzban_username=marzban_username,
        subscription_url=subscription_url,
        vless_link=vless_link,
        ip_limit=0,
    )
    session.add(device)
    await session.flush()

    from bot.keyboards.inline import device_actions_kb

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"✅ Подключение к {location.flag} {location.name} создано!\n\n"
        "Теперь добавьте устройство:",
        reply_markup=device_actions_kb(location_id),
    )
    await callback.answer()


@router.callback_query(LocationCB.filter(lambda c: c.action == "key"))
async def show_key(
    callback: CallbackQuery, callback_data: LocationCB, session: AsyncSession
) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    device_stmt = select(Device).where(
        Device.user_id == user.id, Device.location_id == callback_data.location_id
    )
    device_result = await session.execute(device_stmt)
    device = device_result.scalar_one_or_none()
    if not device:
        await callback.answer("Подключение не найдено.", show_alert=True)
        return

    # Refresh links from Marzban
    loc = device.location
    if loc:
        client = get_marzban_client(
            loc.marzban_url, loc.marzban_username, loc.marzban_password
        )
        try:
            marzban_data = await client.get_user(device.marzban_username)
            links = marzban_data.get("links", [])
            if links:
                device.vless_link = links[0]
            sub_url = marzban_data.get("subscription_url")
            if sub_url:
                device.subscription_url = sub_url
            await session.flush()
        except Exception:
            logger.warning("Failed to refresh links from Marzban for %s", device.marzban_username)

    text = f"🔑 Ключ подключения ({loc.flag} {loc.name}):\n\n"  # type: ignore[union-attr]

    if device.vless_link:
        text += f"`{device.vless_link}`\n\n"

    if device.subscription_url:
        text += f"📋 Subscription URL:\n`{device.subscription_url}`\n\n"

    text += "📱 Скачайте: Hiddify (Android/iOS) или v2rayNG (Android)"

    await callback.answer()

    # Send text message
    from bot.keyboards.inline import back_button
    from aiogram.types import InlineKeyboardMarkup

    await callback.message.edit_text(  # type: ignore[union-attr]
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button("connection")]]),
        parse_mode="Markdown",
    )

    # Send QR code if vless link available
    if device.vless_link:
        try:
            qr_bytes = generate_qr_bytes(device.vless_link)
            await callback.message.answer_photo(  # type: ignore[union-attr]
                BufferedInputFile(qr_bytes, filename="vpn_qr.png"),
                caption="QR-код для подключения",
            )
        except Exception:
            logger.warning("Failed to generate QR code for device %d", device.id)
