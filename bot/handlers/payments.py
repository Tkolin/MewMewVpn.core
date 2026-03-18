from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message, PreCheckoutQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import PaymentMethodCB, main_menu_kb
from shared.config import settings
from shared.models.payment import Payment
from shared.models.user import User
from shared.services.billing import process_successful_payment
from shared.services.payment_heleket import create_heleket_invoice
from shared.services.payment_stars import send_stars_invoice, stars_to_rub
from shared.services.payment_yookassa import create_yookassa_payment

router = Router()
logger = logging.getLogger(__name__)


# ── Payment Method Selection ──


@router.callback_query(PaymentMethodCB.filter(F.method == "stars"))
async def pay_with_stars(callback: CallbackQuery, callback_data: PaymentMethodCB, session: AsyncSession) -> None:
    amount = callback_data.amount
    await callback.answer()
    await send_stars_invoice(callback.bot, callback.from_user.id, amount)  # type: ignore[arg-type]


@router.callback_query(PaymentMethodCB.filter(F.method == "yookassa"))
async def pay_with_yookassa(callback: CallbackQuery, callback_data: PaymentMethodCB, session: AsyncSession) -> None:
    amount = callback_data.amount
    telegram_id = callback.from_user.id

    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    yookassa_id, confirmation_url = await create_yookassa_payment(
        amount,
        description=f"Пополнение VPN на {amount}₽",
        metadata={"user_id": str(user.id)},
    )
    if not yookassa_id or not confirmation_url:
        await callback.answer("Ошибка создания платежа. Попробуйте позже.", show_alert=True)
        return

    payment = Payment(
        user_id=user.id,
        amount=Decimal(str(amount)),
        provider="yookassa",
        provider_payment_id=yookassa_id,
        status="pending",
    )
    session.add(payment)
    await session.flush()

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Оплатить", url=confirmation_url)],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="menu:main")],
        ]
    )
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"💳 Оплата через ЮKassa\n\nСумма: {amount}₽\nНажмите кнопку для оплаты:",
        reply_markup=kb,
    )
    await callback.answer()


@router.callback_query(PaymentMethodCB.filter(F.method == "heleket"))
async def pay_with_heleket(callback: CallbackQuery, callback_data: PaymentMethodCB, session: AsyncSession) -> None:
    amount = callback_data.amount
    telegram_id = callback.from_user.id

    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    order_id = f"vpn_{user.id}_{uuid.uuid4().hex[:8]}"

    payment = Payment(
        user_id=user.id,
        amount=Decimal(str(amount)),
        provider="heleket",
        provider_payment_id=order_id,
        status="pending",
    )
    session.add(payment)
    await session.flush()

    payment_url = await create_heleket_invoice(Decimal(str(amount)), order_id)
    if not payment_url:
        await callback.answer("Ошибка создания платежа. Попробуйте позже.", show_alert=True)
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🪙 Оплатить криптой", url=payment_url)],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="menu:main")],
        ]
    )
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"🪙 Оплата криптой (Heleket)\n\nСумма: {amount}₽\nНажмите кнопку для оплаты:",
        reply_markup=kb,
    )
    await callback.answer()


# ── Telegram Stars Flow ──


@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout: PreCheckoutQuery) -> None:
    await pre_checkout.answer(ok=True)


@router.message(F.successful_payment)
async def process_successful_stars_payment(message: Message, session: AsyncSession) -> None:
    sp = message.successful_payment
    if not sp:
        return

    telegram_id = message.from_user.id  # type: ignore[union-attr]
    user_stmt = select(User).where(User.telegram_id == telegram_id)
    user_result = await session.execute(user_stmt)
    user = user_result.scalar_one_or_none()
    if not user:
        return

    stars_amount = sp.total_amount
    rub_amount = stars_to_rub(stars_amount)

    payment = Payment(
        user_id=user.id,
        amount=rub_amount,
        provider="stars",
        provider_payment_id=sp.telegram_payment_charge_id,
        status="completed",
        completed_at=datetime.now(UTC),
    )
    session.add(payment)
    await session.flush()

    await process_successful_payment(session, message.bot, user.id, rub_amount, payment.id)  # type: ignore[arg-type]

    await message.answer(
        f"💰 Баланс пополнен на {rub_amount}₽ ({stars_amount} ⭐).\nТекущий баланс: {user.balance + rub_amount}₽",
        reply_markup=main_menu_kb(settings.webapp_url),
    )
