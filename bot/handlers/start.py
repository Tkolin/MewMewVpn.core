from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import MenuCB, main_menu_kb, onboarding_kb
from bot.utils.qr import generate_qr_bytes
from shared.config import settings
from shared.models.user import User
from shared.services.marzban import get_default_client

router = Router()
logger = logging.getLogger(__name__)


def _build_full_sub_url(subscription_url: str) -> str:
    return settings.marzban_default_url.rstrip("/") + subscription_url


def _build_main_menu_text(user: User, *, greeting_name: str | None = None) -> tuple[str, str | None]:
    """Build main menu text with user info.

    Returns:
        Tuple of (text, hiddify_url_or_none).
    """
    daily_charge = user.ip_limit * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 0

    lines = [f"👋 Привет, {greeting_name}!\n"] if greeting_name else ["📋 Главное меню\n"]

    lines.append(f"💰 Баланс: {user.balance}₽")
    if user.ip_limit > 0:
        lines.append(f"📱 Одновременных IP: {user.ip_limit}")
        lines.append(f"💸 Расход: {daily_charge}₽/день")
        lines.append(f"📅 Хватит на: {days_left} дней")
    else:
        lines.append("📱 VPN не активен")

    hiddify_url: str | None = None
    if user.subscription_url and user.ip_limit > 0:
        full_sub_url = _build_full_sub_url(user.subscription_url)
        hiddify_url = f"hiddify://import/{full_sub_url}"
        lines.append("")
        lines.append("🔗 Ссылка для подключения:")
        lines.append(f"```\n{full_sub_url}\n```")
    elif not user.marzban_username:
        lines.append("\n🌍 Подключение отсутствует. Напишите /start чтобы создать.")

    return "\n".join(lines), hiddify_url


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

        # Auto-create Marzban user with ip_limit=1
        marzban_username = f"u{user.id}"
        client = get_default_client()
        try:
            marzban_user = await client.create_user(marzban_username, ip_limit=1)
            links = marzban_user.get("links", [])
            user.marzban_username = marzban_username
            user.vless_link = links[0] if links else None
            user.subscription_url = marzban_user.get("subscription_url")
            user.ip_limit = 1
            await session.flush()
            logger.info("Auto-created Marzban user for user %d", user.id)
        except Exception:
            logger.exception("Failed to auto-create Marzban user for user %d", user.id)

    # Onboarding for new users: show welcome message with QR + Hiddify link
    if is_new_user:
        first_name = message.from_user.first_name  # type: ignore[union-attr]

        if user.subscription_url:
            full_sub_url = _build_full_sub_url(user.subscription_url)
            hiddify_url = f"hiddify://import/{full_sub_url}"

            welcome_text = (
                f"👋 Привет, {first_name}!\n\n"
                f"Мы начислили вам тестовые 50₽ на баланс.\n\n"
                f"Ваше подключение уже готово!\n"
                f"Нажмите кнопку ниже чтобы открыть в Hiddify, "
                f"или отсканируйте QR-код:"
            )

            qr_bytes = generate_qr_bytes(full_sub_url)
            qr_photo = BufferedInputFile(qr_bytes, filename="qr.png")
            await message.answer_photo(
                photo=qr_photo,
                caption=welcome_text,
                reply_markup=onboarding_kb(hiddify_url),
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
                inline_keyboard=[[InlineKeyboardButton(text="Далее ▶️", callback_data=MenuCB(action="main").pack())]]
            ),
        )
        return

    text, hiddify_url = _build_main_menu_text(
        user,
        greeting_name=message.from_user.first_name,  # type: ignore[union-attr]
    )
    await message.answer(text, reply_markup=main_menu_kb(hiddify_url), parse_mode="Markdown")


@router.callback_query(MenuCB.filter(F.action == "main"))
async def back_to_main(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    text, hiddify_url = _build_main_menu_text(user)
    # If the previous message was a photo (e.g. onboarding QR), we can't edit_text — send new message
    if callback.message and callback.message.photo:  # type: ignore[union-attr]
        await callback.message.delete()  # type: ignore[union-attr]
        await callback.message.answer(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_kb(hiddify_url),
            parse_mode="Markdown",
        )
    else:
        await callback.message.edit_text(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_kb(hiddify_url),
            parse_mode="Markdown",
        )
    await callback.answer()
