from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import MenuCB, main_menu_kb
from bot.models.user import User

router = Router()
logger = logging.getLogger(__name__)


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
            balance=Decimal("0"),
            referrer_id=referrer_id,
            referral_percent=Decimal(str(settings.referral_percent)),
        )
        session.add(user)
        await session.flush()
        logger.info("New user registered: telegram_id=%d, referrer_id=%s", telegram_id, referrer_id)

    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n\n"  # type: ignore[union-attr]
        "Добро пожаловать в VPN-бот.\n"
        "Выберите действие:",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(MenuCB.filter(lambda c: c.action == "main"))
async def back_to_main(callback: CallbackQuery) -> None:
    await callback.message.edit_text(  # type: ignore[union-attr]
        "Главное меню — выберите действие:",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()
