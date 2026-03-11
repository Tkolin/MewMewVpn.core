from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Router
from aiogram.types import CallbackQuery
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import (
    DeviceCB,
    MenuCB,
    device_actions_kb,
    device_location_select_kb,
    main_menu_kb,
)
from bot.models.device import Device
from bot.models.location import Location
from bot.models.user import User
from bot.services.marzban import get_marzban_client

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(MenuCB.filter(lambda c: c.action == "devices"))
async def show_devices(callback: CallbackQuery, session: AsyncSession) -> None:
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

    total_devices = sum(d.ip_limit for d in devices)
    daily_charge = total_devices * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 999

    text = (
        f"📱 Устройства\n\n"
        f"Активных: {total_devices}\n"
        f"Расход: {daily_charge}₽/день\n"
        f"Хватит на: {days_left} дней\n\n"
    )

    if devices:
        for d in devices:
            loc = d.location
            if loc:
                text += f"{loc.flag} {loc.name} — {d.ip_limit} устройств\n"

    # Build location list for actions
    loc_data = []
    for d in devices:
        loc = d.location
        if loc:
            loc_data.append((loc.id, loc.name, loc.flag, d.ip_limit))

    if loc_data:
        # Show device actions per location
        if len(loc_data) == 1:
            kb = device_actions_kb(loc_data[0][0])
        else:
            kb = device_location_select_kb(loc_data, "manage")
    else:
        text += "\nУ вас нет подключений. Создайте первое через 🌍 Подключение."
        kb = main_menu_kb()

    await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(DeviceCB.filter(lambda c: c.action == "manage"))
async def manage_device_location(callback: CallbackQuery, callback_data: DeviceCB) -> None:
    await callback.message.edit_text(  # type: ignore[union-attr]
        "Выберите действие:",
        reply_markup=device_actions_kb(callback_data.location_id),
    )
    await callback.answer()


@router.callback_query(DeviceCB.filter(lambda c: c.action == "add"))
async def add_device(
    callback: CallbackQuery, callback_data: DeviceCB, session: AsyncSession
) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    if user.balance < Decimal(str(settings.device_price_per_day)):
        from bot.keyboards.inline import topup_button

        await callback.message.edit_text(  # type: ignore[union-attr]
            f"Недостаточно средств. Нужно минимум {settings.device_price_per_day}₽.",
            reply_markup=topup_button(),
        )
        await callback.answer()
        return

    location_id = callback_data.location_id
    device_stmt = select(Device).where(
        Device.user_id == user.id, Device.location_id == location_id
    )
    device_result = await session.execute(device_stmt)
    device = device_result.scalar_one_or_none()

    if not device:
        await callback.answer("Устройство не найдено. Сначала создайте подключение.", show_alert=True)
        return

    loc_stmt = select(Location).where(Location.id == location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one()

    new_limit = device.ip_limit + 1
    client = get_marzban_client(
        location.marzban_url, location.marzban_username, location.marzban_password
    )

    try:
        await client.set_ip_limit(device.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        await callback.answer("Ошибка Marzban. Попробуйте позже.", show_alert=True)
        return

    device.ip_limit = new_limit
    await session.flush()

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"✅ Добавлено! Всего устройств: {new_limit}",
        reply_markup=device_actions_kb(location_id),
    )
    await callback.answer()


@router.callback_query(DeviceCB.filter(lambda c: c.action == "remove"))
async def remove_device(
    callback: CallbackQuery, callback_data: DeviceCB, session: AsyncSession
) -> None:
    telegram_id = callback.from_user.id
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    location_id = callback_data.location_id
    device_stmt = select(Device).where(
        Device.user_id == user.id, Device.location_id == location_id
    )
    device_result = await session.execute(device_stmt)
    device = device_result.scalar_one_or_none()

    if not device or device.ip_limit <= 0:
        await callback.answer("Нечего убирать.", show_alert=True)
        return

    loc_stmt = select(Location).where(Location.id == location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one()

    new_limit = device.ip_limit - 1
    client = get_marzban_client(
        location.marzban_url, location.marzban_username, location.marzban_password
    )

    try:
        await client.set_ip_limit(device.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        await callback.answer("Ошибка Marzban. Попробуйте позже.", show_alert=True)
        return

    device.ip_limit = new_limit
    await session.flush()

    msg = f"Убрано. Всего: {new_limit}"
    if new_limit == 0:
        msg = "Все устройства отключены."

    await callback.message.edit_text(  # type: ignore[union-attr]
        msg, reply_markup=device_actions_kb(location_id)
    )
    await callback.answer()
