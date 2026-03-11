from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.keyboards.inline import (
    AdminCB,
    BroadcastCB,
    admin_location_kb,
    admin_menu_kb,
    admin_user_kb,
    broadcast_audience_kb,
    confirm_broadcast_kb,
)
from bot.models.device import Device
from bot.models.location import Location
from bot.models.payment import Payment
from bot.models.user import User
from bot.services.notifications import broadcast_message

router = Router()
logger = logging.getLogger(__name__)


class AdminStates(StatesGroup):
    waiting_user_search = State()
    waiting_credit_amount = State()
    waiting_ref_percent = State()
    waiting_broadcast_text = State()
    confirm_broadcast = State()


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


@router.message(Command("admin"))
async def cmd_admin(message: Message, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return

    # Statistics
    user_count = (await session.execute(select(func.count()).select_from(User))).scalar()

    active_users_stmt = (
        select(func.count(func.distinct(Device.user_id)))
        .where(Device.ip_limit > 0)
    )
    active_users = (await session.execute(active_users_stmt)).scalar()

    total_devices = (
        await session.execute(
            select(func.coalesce(func.sum(Device.ip_limit), 0)).where(Device.ip_limit > 0)
        )
    ).scalar()

    today = datetime.now(timezone.utc).date()
    revenue_today = (
        await session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.status == "completed",
                func.date(Payment.completed_at) == today,
            )
        )
    ).scalar()

    month_start = today.replace(day=1)
    revenue_month = (
        await session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.status == "completed",
                Payment.completed_at >= datetime.combine(month_start, datetime.min.time()),
            )
        )
    ).scalar()

    billing_status = "⏸ на паузе" if settings.billing_paused else "✅ активно"

    text = (
        f"📊 Статистика:\n\n"
        f"👥 Юзеров: {user_count}\n"
        f"✅ Активных: {active_users}\n"
        f"📱 Устройств: {total_devices}\n"
        f"💰 Выручка сегодня: {revenue_today}₽\n"
        f"💰 Выручка за месяц: {revenue_month}₽\n"
        f"⏸ Списание: {billing_status}"
    )

    await message.answer(text, reply_markup=admin_menu_kb())


@router.callback_query(AdminCB.filter(lambda c: c.action == "users"))
async def admin_search_user(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_user_search)
    await callback.message.edit_text("Введите Telegram ID или @username пользователя:")  # type: ignore[union-attr]
    await callback.answer()


@router.message(AdminStates.waiting_user_search)
async def admin_process_user_search(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return

    search = message.text.strip()  # type: ignore[union-attr]
    await state.clear()

    if search.startswith("@"):
        stmt = select(User).where(User.username == search.lstrip("@"))
    else:
        try:
            tid = int(search)
            stmt = select(User).where(User.telegram_id == tid)
        except ValueError:
            await message.answer("Некорректный ввод. Введите Telegram ID или @username.")
            return

    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        await message.answer("Пользователь не найден.")
        return

    total_devices = sum(d.ip_limit for d in user.devices)

    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count = (await session.execute(ref_count_stmt)).scalar()

    text = (
        f"👤 Пользователь:\n\n"
        f"ID: {user.telegram_id}\n"
        f"Username: @{user.username or '—'}\n"
        f"Имя: {user.first_name or '—'}\n"
        f"Баланс: {user.balance}₽\n"
        f"Устройств: {total_devices}\n"
        f"Рефералов: {ref_count}\n"
        f"Реф. %: {user.referral_percent}%\n"
        f"Активен: {'✅' if user.is_active else '❌'}\n"
        f"Регистрация: {user.created_at.strftime('%d.%m.%Y')}"
    )

    await message.answer(text, reply_markup=admin_user_kb(user.id))


@router.callback_query(AdminCB.filter(lambda c: c.action == "credit"))
async def admin_credit_start(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_credit_amount)
    await state.update_data(target_user_id=callback_data.target_id)
    await callback.message.edit_text("Введите сумму для начисления:")  # type: ignore[union-attr]
    await callback.answer()


@router.message(AdminStates.waiting_credit_amount)
async def admin_credit_process(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return

    try:
        amount = Decimal(message.text.strip())  # type: ignore[union-attr]
    except Exception:
        await message.answer("Введите число.")
        return

    data = await state.get_data()
    await state.clear()
    target_user_id = data["target_user_id"]

    stmt = select(User).where(User.id == target_user_id).with_for_update()
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await message.answer("Пользователь не найден.")
        return

    user.balance += amount
    await session.flush()

    await message.answer(
        f"✅ Начислено {amount}₽ пользователю {user.telegram_id}.\n"
        f"Новый баланс: {user.balance}₽",
        reply_markup=admin_menu_kb(),
    )


@router.callback_query(AdminCB.filter(lambda c: c.action == "block"))
async def admin_block_user(
    callback: CallbackQuery, callback_data: AdminCB, session: AsyncSession
) -> None:
    if not is_admin(callback.from_user.id):
        return

    stmt = select(User).where(User.id == callback_data.target_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await callback.answer("Пользователь не найден.", show_alert=True)
        return

    user.is_active = not user.is_active
    await session.flush()

    status = "заблокирован" if not user.is_active else "разблокирован"
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Пользователь {user.telegram_id} {status}.",
        reply_markup=admin_menu_kb(),
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(lambda c: c.action == "set_ref_pct"))
async def admin_set_ref_pct_start(
    callback: CallbackQuery, callback_data: AdminCB, state: FSMContext
) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_ref_percent)
    await state.update_data(target_user_id=callback_data.target_id)
    await callback.message.edit_text("Введите новый реферальный процент (число):")  # type: ignore[union-attr]
    await callback.answer()


@router.message(AdminStates.waiting_ref_percent)
async def admin_set_ref_pct_process(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return

    try:
        pct = Decimal(message.text.strip())  # type: ignore[union-attr]
    except Exception:
        await message.answer("Введите число.")
        return

    data = await state.get_data()
    await state.clear()
    target_user_id = data["target_user_id"]

    stmt = select(User).where(User.id == target_user_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        await message.answer("Пользователь не найден.")
        return

    user.referral_percent = pct
    await session.flush()

    await message.answer(
        f"✅ Реферальный % для {user.telegram_id} установлен: {pct}%",
        reply_markup=admin_menu_kb(),
    )


# ── Broadcast ──


@router.callback_query(AdminCB.filter(lambda c: c.action == "broadcast"))
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_broadcast_text)
    await callback.message.edit_text("Введите текст рассылки (Markdown поддерживается):")  # type: ignore[union-attr]
    await callback.answer()


@router.message(AdminStates.waiting_broadcast_text)
async def admin_broadcast_text(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return
    await state.update_data(broadcast_text=message.text)
    await state.set_state(AdminStates.confirm_broadcast)
    await message.answer(
        "Выберите аудиторию:",
        reply_markup=broadcast_audience_kb(),
    )


@router.callback_query(BroadcastCB.filter(), AdminStates.confirm_broadcast)
async def admin_broadcast_audience(
    callback: CallbackQuery, callback_data: BroadcastCB, state: FSMContext, session: AsyncSession
) -> None:
    if not is_admin(callback.from_user.id):
        return

    audience = callback_data.audience

    if audience == "all":
        stmt = select(User.telegram_id).where(User.is_active.is_(True))
    elif audience == "active":
        stmt = (
            select(User.telegram_id)
            .join(Device, Device.user_id == User.id)
            .where(User.is_active.is_(True), Device.ip_limit > 0)
            .distinct()
        )
    else:  # inactive
        active_users = (
            select(Device.user_id).where(Device.ip_limit > 0).distinct().subquery()
        )
        stmt = select(User.telegram_id).where(
            User.is_active.is_(True),
            User.id.notin_(select(active_users.c.user_id)),
        )

    result = await session.execute(stmt)
    user_ids = [row[0] for row in result.all()]

    await state.update_data(broadcast_user_ids=user_ids, broadcast_audience=audience)

    audience_names = {"all": "Всем", "active": "Активным", "inactive": "Отключённым"}
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Отправить {len(user_ids)} юзерам ({audience_names.get(audience, audience)})?\n\n",
        reply_markup=confirm_broadcast_kb(),
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(lambda c: c.action == "confirm_broadcast"))
async def admin_broadcast_confirm(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    if not is_admin(callback.from_user.id):
        return

    data = await state.get_data()
    await state.clear()

    text = data.get("broadcast_text", "")
    user_ids = data.get("broadcast_user_ids", [])

    await callback.message.edit_text("📢 Рассылка запущена...")  # type: ignore[union-attr]
    await callback.answer()

    sent, errors = await broadcast_message(callback.bot, user_ids, text)  # type: ignore[arg-type]

    await callback.message.answer(  # type: ignore[union-attr]
        f"✅ Рассылка завершена.\nОтправлено: {sent}\nОшибок: {errors}",
        reply_markup=admin_menu_kb(),
    )


@router.callback_query(AdminCB.filter(lambda c: c.action == "cancel_broadcast"))
async def admin_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Рассылка отменена.", reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()


# ── Billing Toggle ──


@router.callback_query(AdminCB.filter(lambda c: c.action == "toggle_billing"))
async def admin_toggle_billing(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    settings.billing_paused = not settings.billing_paused
    status = "⚠️ Списание приостановлено" if settings.billing_paused else "✅ Списание возобновлено"

    await callback.message.edit_text(status, reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()


# ── Locations Management ──


@router.callback_query(AdminCB.filter(lambda c: c.action == "locations"))
async def admin_locations(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id):
        return

    loc_stmt = select(Location)
    loc_result = await session.execute(loc_stmt)
    locations = list(loc_result.scalars().all())

    if not locations:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "Нет локаций.", reply_markup=admin_menu_kb()
        )
        await callback.answer()
        return

    text = "🌍 Локации:\n\n"
    for loc in locations:
        # Count devices on this location
        dev_stmt = select(func.coalesce(func.sum(Device.ip_limit), 0)).where(
            Device.location_id == loc.id
        )
        dev_count = (await session.execute(dev_stmt)).scalar()

        status = "✅ online" if loc.is_available else "❌ offline"
        text += f"{loc.flag} {loc.name} — {status} — {dev_count} устройств\n"

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    buttons: list[list[InlineKeyboardButton]] = []
    for loc in locations:
        toggle_text = "❌" if loc.is_available else "✅"
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{toggle_text} {loc.flag} {loc.name}",
                    callback_data=AdminCB(action="toggle_location", target_id=loc.id).pack(),
                )
            ]
        )
    buttons.append(
        [InlineKeyboardButton(text="◀️ Назад", callback_data=AdminCB(action="back").pack())]
    )

    await callback.message.edit_text(  # type: ignore[union-attr]
        text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(lambda c: c.action == "toggle_location"))
async def admin_toggle_location(
    callback: CallbackQuery, callback_data: AdminCB, session: AsyncSession
) -> None:
    if not is_admin(callback.from_user.id):
        return

    loc_stmt = select(Location).where(Location.id == callback_data.target_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one_or_none()
    if not location:
        await callback.answer("Локация не найдена.", show_alert=True)
        return

    location.is_available = not location.is_available
    await session.flush()

    status = "включена" if location.is_available else "отключена"
    await callback.answer(f"Локация {location.name} {status}")

    # Refresh locations list
    await admin_locations(callback, session)


@router.callback_query(AdminCB.filter(lambda c: c.action == "back"))
async def admin_back(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()
