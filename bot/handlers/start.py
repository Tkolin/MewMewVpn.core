from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import MenuCB, main_menu_kb, onboarding_kb
from bot.models.device import Device
from bot.models.location import Location
from bot.models.user import User
from bot.services.marzban import get_marzban_client
from bot.utils.qr import generate_qr_bytes

router = Router()
logger = logging.getLogger(__name__)


async def _build_main_menu_text(
    user: User, session: AsyncSession, *, greeting_name: str | None = None
) -> tuple[str, list[tuple[str, str, str]]]:
    """Build main menu text with user info and connection links.

    Returns:
        Tuple of (text, hiddify_links) where hiddify_links is a list of
        (flag, name, hiddify_deep_link_url) for active devices.
    """
    # Fetch devices with locations
    device_stmt = select(Device).where(Device.user_id == user.id)
    device_result = await session.execute(device_stmt)
    devices = list(device_result.scalars().all())

    total_devices = sum(d.ip_limit for d in devices)
    daily_charge = total_devices * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 0

    # Header
    lines = [f"👋 Привет, {greeting_name}!\n"] if greeting_name else ["📋 Главное меню\n"]

    # User info
    lines.append(f"💰 Баланс: {user.balance}₽")
    if total_devices > 0:
        device_info = ""
        for d in devices:
            if d.ip_limit > 0 and d.location:
                device_info += f"{d.location.flag}×{d.ip_limit} "
        lines.append(f"📱 Устройств: {total_devices} ({device_info.strip()})")
        lines.append(f"💸 Расход: {daily_charge}₽/день")
        lines.append(f"📅 Хватит на: {days_left} дней")
    else:
        lines.append("📱 Устройств: 0")

    # Connection links
    active_devices = [d for d in devices if d.subscription_url and d.ip_limit > 0]
    hiddify_links: list[tuple[str, str, str]] = []
    if active_devices:
        lines.append("")
        lines.append("🔗 Ссылки для подключения:")
        for d in active_devices:
            loc = d.location
            if loc:
                full_sub_url = loc.marzban_url.rstrip("/") + d.subscription_url
                hiddify_url = f"hiddify://import/{full_sub_url}"
                lines.append(f"\n{loc.flag} {loc.name}:")
                lines.append(f"```\n{full_sub_url}\n```")
                hiddify_links.append((loc.flag, loc.name, hiddify_url))
    elif not devices:
        lines.append("\n🌍 Подключение отсутствует. Напишите /start чтобы создать.")

    return "\n".join(lines), hiddify_links


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    telegram_id = message.from_user.id  # type: ignore[union-attr]

    # Check if user exists
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    is_new_user = False
    if user is None:
        is_new_user = True
        # Parse referral deep link
        referrer_id: int | None = None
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
            referral_percent=Decimal(str(settings.referral_percent)),
        )
        session.add(user)
        await session.flush()
        logger.info("New user registered: telegram_id=%d, referrer_id=%s, balance=50₽", telegram_id, referrer_id)

        # Auto-create default connection with 1 device
        loc_stmt = select(Location).where(Location.is_available.is_(True)).order_by(Location.id).limit(1)
        loc_result = await session.execute(loc_stmt)
        location = loc_result.scalar_one_or_none()

        if location:
            marzban_username = f"u{user.id}_{location.id}"
            client = get_marzban_client(location.marzban_url, location.marzban_username, location.marzban_password)
            try:
                marzban_user = await client.create_user(marzban_username, ip_limit=1)
                links = marzban_user.get("links", [])
                vless_link = links[0] if links else None
                subscription_url = marzban_user.get("subscription_url")

                device = Device(
                    user_id=user.id,
                    location_id=location.id,
                    marzban_username=marzban_username,
                    subscription_url=subscription_url,
                    vless_link=vless_link,
                    ip_limit=1,
                )
                session.add(device)
                await session.flush()
                logger.info(
                    "Auto-created connection for user %d at %s %s",
                    user.id,
                    location.flag,
                    location.name,
                )
            except Exception:
                logger.exception("Failed to auto-create connection for user %d", user.id)

    # Onboarding for new users: show welcome message with QR + Hiddify link
    if is_new_user:
        first_name = message.from_user.first_name  # type: ignore[union-attr]
        # Find the device we just created
        dev_stmt = select(Device).where(Device.user_id == user.id, Device.ip_limit > 0)
        dev_result = await session.execute(dev_stmt)
        onboard_device = dev_result.scalars().first()

        if onboard_device and onboard_device.subscription_url and onboard_device.location:
            loc = onboard_device.location
            full_sub_url = loc.marzban_url.rstrip("/") + onboard_device.subscription_url
            hiddify_url = f"hiddify://import/{full_sub_url}"

            welcome_text = (
                f"👋 Привет, {first_name}!\n\n"
                f"Мы начислили вам тестовые 50₽ на баланс.\n\n"
                f"Ваше подключение {loc.flag} {loc.name} уже готово!\n"
                f"Нажмите кнопку ниже чтобы открыть в Hiddify, "
                f"или отсканируйте QR-код:"
            )

            qr_bytes = generate_qr_bytes(full_sub_url)
            qr_photo = BufferedInputFile(qr_bytes, filename="qr.png")
            await message.answer_photo(
                photo=qr_photo,
                caption=welcome_text,
                reply_markup=onboarding_kb(hiddify_url, loc.flag, loc.name),
            )
            return

        # Fallback if connection wasn't created
        welcome_text = (
            f"👋 Привет, {first_name}!\n\n"
            f"Мы начислили вам тестовые 50₽ на баланс.\n"
            f"Нажмите «Далее» чтобы перейти в главное меню."
        )
        await message.answer(
            welcome_text,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="Далее ▶️", callback_data=MenuCB(action="main").pack())]
                ]
            ),
        )
        return

    text, hiddify_links = await _build_main_menu_text(
        user,
        session,
        greeting_name=message.from_user.first_name,  # type: ignore[union-attr]
    )
    await message.answer(text, reply_markup=main_menu_kb(hiddify_links), parse_mode="Markdown")


@router.callback_query(MenuCB.filter(F.action == "main"))
async def back_to_main(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    text, hiddify_links = await _build_main_menu_text(user, session)
    # If the previous message was a photo (e.g. onboarding QR), we can't edit_text — send new message
    if callback.message and callback.message.photo:  # type: ignore[union-attr]
        await callback.message.delete()  # type: ignore[union-attr]
        await callback.message.answer(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_kb(hiddify_links),
            parse_mode="Markdown",
        )
    else:
        await callback.message.edit_text(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_kb(hiddify_links),
            parse_mode="Markdown",
        )
    await callback.answer()
