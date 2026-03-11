from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import (
    BalanceCB,
    MenuCB,
    balance_menu_kb,
    main_menu_kb,
    payment_method_kb,
    topup_amounts_kb,
)
from bot.models.billing_log import BillingLog
from bot.models.device import Device
from bot.models.payment import Payment
from bot.models.user import User

router = Router()
logger = logging.getLogger(__name__)


class TopupStates(StatesGroup):
    waiting_custom_amount = State()


@router.callback_query(MenuCB.filter(lambda c: c.action == "balance"))
async def show_balance(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    device_stmt = select(func.coalesce(func.sum(Device.ip_limit), 0)).where(
        Device.user_id == user.id
    )
    device_result = await session.execute(device_stmt)
    total_devices = int(device_result.scalar())

    daily_charge = total_devices * settings.device_price_per_day
    days_left = int(user.balance / daily_charge) if daily_charge > 0 else 999

    text = (
        f"💰 Баланс: {user.balance}₽\n"
        f"💸 Расход: {daily_charge}₽/день\n"
        f"📅 Хватит на: {days_left} дней"
    )

    await callback.message.edit_text(text, reply_markup=balance_menu_kb())  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(BalanceCB.filter(lambda c: c.action == "topup"))
async def topup_select_amount(callback: CallbackQuery) -> None:
    await callback.message.edit_text(  # type: ignore[union-attr]
        "Выберите сумму пополнения:", reply_markup=topup_amounts_kb()
    )
    await callback.answer()


@router.callback_query(BalanceCB.filter(lambda c: c.action == "amount"))
async def topup_select_method(callback: CallbackQuery, callback_data: BalanceCB) -> None:
    amount = callback_data.amount
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Сумма: {amount}₽\nВыберите способ оплаты:",
        reply_markup=payment_method_kb(amount),
    )
    await callback.answer()


@router.callback_query(BalanceCB.filter(lambda c: c.action == "custom"))
async def topup_custom_amount(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(TopupStates.waiting_custom_amount)
    await callback.message.edit_text("Введите сумму пополнения (в рублях):")  # type: ignore[union-attr]
    await callback.answer()


@router.message(TopupStates.waiting_custom_amount)
async def process_custom_amount(message: Message, state: FSMContext) -> None:
    try:
        amount = int(message.text.strip())  # type: ignore[union-attr]
        if amount < 10:
            await message.answer("Минимальная сумма — 10₽. Попробуйте ещё раз:")
            return
        if amount > 100000:
            await message.answer("Максимальная сумма — 100 000₽. Попробуйте ещё раз:")
            return
    except (ValueError, AttributeError):
        await message.answer("Введите число. Попробуйте ещё раз:")
        return

    await state.clear()
    await message.answer(
        f"Сумма: {amount}₽\nВыберите способ оплаты:",
        reply_markup=payment_method_kb(amount),
    )


@router.callback_query(BalanceCB.filter(lambda c: c.action == "history"))
async def show_payment_history(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    payment_stmt = (
        select(Payment)
        .where(Payment.user_id == user.id, Payment.status == "completed")
        .order_by(Payment.created_at.desc())
        .limit(15)
    )
    payment_result = await session.execute(payment_stmt)
    payments = list(payment_result.scalars().all())

    if not payments:
        text = "История пуста."
    else:
        lines = []
        for p in payments:
            date_str = p.created_at.strftime("%d.%m")
            lines.append(f"{date_str} — пополнение +{p.amount}₽ {p.provider}")
        text = "\n".join(lines)

    from bot.keyboards.inline import back_button
    from aiogram.types import InlineKeyboardMarkup

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"📊 История платежей:\n\n{text}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button("balance")]]),
    )
    await callback.answer()


@router.callback_query(BalanceCB.filter(lambda c: c.action == "billing_history"))
async def show_billing_history(callback: CallbackQuery, session: AsyncSession) -> None:
    telegram_id = callback.from_user.id
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    billing_stmt = (
        select(BillingLog)
        .where(BillingLog.user_id == user.id)
        .order_by(BillingLog.created_at.desc())
        .limit(15)
    )
    billing_result = await session.execute(billing_stmt)
    logs = list(billing_result.scalars().all())

    if not logs:
        text = "История списаний пуста."
    else:
        lines = []
        for log in logs:
            date_str = log.billed_for_date.strftime("%d.%m")
            if log.status == "charged":
                lines.append(
                    f"{date_str} — списано {log.amount}₽ ({log.devices_count} устр.) — остаток {log.balance_after}₽"
                )
            else:
                lines.append(f"{date_str} — недостаточно средств ({log.amount}₽)")
        text = "\n".join(lines)

    from bot.keyboards.inline import back_button
    from aiogram.types import InlineKeyboardMarkup

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"📊 История списаний:\n\n{text}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[back_button("cabinet")]]),
    )
    await callback.answer()
