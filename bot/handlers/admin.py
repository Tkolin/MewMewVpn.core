from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import Decimal

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import (
    AdminCB,
    BroadcastCB,
    admin_menu_kb,
    admin_user_kb,
    broadcast_audience_kb,
    confirm_broadcast_kb,
)
from shared.config import settings
from shared.models.payment import Payment
from shared.models.user import User
from shared.services.notifications import broadcast_message

router = Router()
logger = logging.getLogger(__name__)


class AdminStates(StatesGroup):
    waiting_user_search = State()
    waiting_credit_amount = State()
    waiting_ref_reward = State()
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

    active_users_stmt = select(func.count()).select_from(User).where(User.remnawave_uuid.is_not(None))
    active_users = (await session.execute(active_users_stmt)).scalar()

    total_ips = active_users  # device limits are managed in Remnawave

    today = datetime.now(UTC).date()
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
        f"📱 Всего IP: {total_ips}\n"
        f"💰 Выручка сегодня: {revenue_today}₽\n"
        f"💰 Выручка за месяц: {revenue_month}₽\n"
        f"⏸ Списание: {billing_status}"
    )

    await message.answer(text, reply_markup=admin_menu_kb())


@router.callback_query(AdminCB.filter(F.action == "users"))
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

    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count = (await session.execute(ref_count_stmt)).scalar()

    text = (
        f"👤 Пользователь:\n\n"
        f"ID: {user.telegram_id}\n"
        f"Username: @{user.username or '—'}\n"
        f"Имя: {user.first_name or '—'}\n"
        f"Баланс: {user.balance}₽\n"
        f"VPN: {'✅' if user.remnawave_uuid else '❌'}\n"
        f"Рефералов: {ref_count}\n"
        f"Реф. бонус: {user.referral_reward}₽\n"
        f"Активен: {'✅' if user.is_active else '❌'}\n"
        f"Регистрация: {user.created_at.strftime('%d.%m.%Y')}"
    )

    await message.answer(text, reply_markup=admin_user_kb(user.id))


@router.callback_query(AdminCB.filter(F.action == "credit"))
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
        f"✅ Начислено {amount}₽ пользователю {user.telegram_id}.\nНовый баланс: {user.balance}₽",
        reply_markup=admin_menu_kb(),
    )


@router.callback_query(AdminCB.filter(F.action == "block"))
async def admin_block_user(callback: CallbackQuery, callback_data: AdminCB, session: AsyncSession) -> None:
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


@router.callback_query(AdminCB.filter(F.action == "set_ref_pct"))
async def admin_set_ref_reward_start(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_ref_reward)
    await state.update_data(target_user_id=callback_data.target_id)
    await callback.message.edit_text("Введите реферальный бонус за пополнение (₽):")  # type: ignore[union-attr]
    await callback.answer()


@router.message(AdminStates.waiting_ref_reward)
async def admin_set_ref_reward_process(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not is_admin(message.from_user.id):  # type: ignore[union-attr]
        return

    try:
        reward = Decimal(message.text.strip())  # type: ignore[union-attr]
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

    user.referral_reward = reward
    await session.flush()

    await message.answer(
        f"✅ Реферальный бонус для {user.telegram_id} установлен: {reward}₽",
        reply_markup=admin_menu_kb(),
    )


# ── Broadcast ──


@router.callback_query(AdminCB.filter(F.action == "broadcast"))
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
        stmt = select(User.telegram_id).where(User.is_active.is_(True), User.remnawave_uuid.is_not(None))
    else:  # inactive
        stmt = select(User.telegram_id).where(User.is_active.is_(True), User.remnawave_uuid.is_(None))

    result = await session.execute(stmt)
    user_ids = [row[0] for row in result.all()]

    await state.update_data(broadcast_user_ids=user_ids, broadcast_audience=audience)

    audience_names = {"all": "Всем", "active": "Активным", "inactive": "Отключённым"}
    await callback.message.edit_text(  # type: ignore[union-attr]
        f"Отправить {len(user_ids)} юзерам ({audience_names.get(audience, audience)})?\n\n",
        reply_markup=confirm_broadcast_kb(),
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "confirm_broadcast"))
async def admin_broadcast_confirm(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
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


@router.callback_query(AdminCB.filter(F.action == "cancel_broadcast"))
async def admin_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Рассылка отменена.", reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()


# ── Billing Toggle & Test ──


@router.callback_query(AdminCB.filter(F.action == "test_billing"))
async def admin_test_billing(callback: CallbackQuery, session: AsyncSession) -> None:
    if not is_admin(callback.from_user.id):
        return

    from shared.services.billing import run_daily_billing

    # Temporarily unpause billing for the test run
    was_paused = settings.billing_paused
    settings.billing_paused = False

    await callback.message.edit_text("🧪 Запуск тестового списания...")  # type: ignore[union-attr]
    await callback.answer()

    try:
        result = await run_daily_billing(session, callback.bot)
        text = (
            f"🧪 Тестовое списание завершено:\n\n"
            f"✅ Списано: {result.charged}\n"
            f"❌ Недостаточно средств: {result.insufficient}\n"
            f"⚠️ Ошибок: {result.errors}\n"
            f"💰 Всего списано: {result.total_amount}₽"
        )
    except Exception:
        logger.exception("Test billing failed")
        text = "❌ Тестовое списание завершилось с ошибкой."
        await session.rollback()
    finally:
        settings.billing_paused = was_paused

    await callback.message.answer(text, reply_markup=admin_menu_kb())  # type: ignore[union-attr]


@router.callback_query(AdminCB.filter(F.action == "toggle_billing"))
async def admin_toggle_billing(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    settings.billing_paused = not settings.billing_paused
    status = "⚠️ Списание приостановлено" if settings.billing_paused else "✅ Списание возобновлено"

    await callback.message.edit_text(status, reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "back"))
async def admin_back(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_kb())  # type: ignore[union-attr]
    await callback.answer()
