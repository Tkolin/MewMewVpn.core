from __future__ import annotations

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

# ── Callback Data Factories ──


class MenuCB(CallbackData, prefix="menu"):
    action: str


class BalanceCB(CallbackData, prefix="balance"):
    action: str
    amount: int = 0


class PaymentMethodCB(CallbackData, prefix="pay"):
    method: str
    amount: int


class AdminCB(CallbackData, prefix="admin"):
    action: str
    target_id: int = 0


class BroadcastCB(CallbackData, prefix="broadcast"):
    audience: str


# ── Keyboards ──


def main_menu_kb(webapp_url: str) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    if webapp_url:
        buttons.append([InlineKeyboardButton(text="🔑 Личный кабинет", web_app=WebAppInfo(url=webapp_url))])
    buttons.append([InlineKeyboardButton(text="❓ Возникли проблемы?", callback_data=MenuCB(action="faq").pack())])
    buttons.append(
        [InlineKeyboardButton(text="🤝 Реферальная система", callback_data=MenuCB(action="referral").pack())]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👥 Юзеры", callback_data=AdminCB(action="users").pack()),
                InlineKeyboardButton(text="📢 Рассылка", callback_data=AdminCB(action="broadcast").pack()),
            ],
            [
                InlineKeyboardButton(
                    text="⏸ Пауза списания",
                    callback_data=AdminCB(action="toggle_billing").pack(),
                ),
                InlineKeyboardButton(
                    text="🧪 Тест списания",
                    callback_data=AdminCB(action="test_billing").pack(),
                ),
            ],
        ]
    )


def admin_user_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💰 Начислить",
                    callback_data=AdminCB(action="credit", target_id=user_id).pack(),
                ),
                InlineKeyboardButton(
                    text="🚫 Заблокировать",
                    callback_data=AdminCB(action="block", target_id=user_id).pack(),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📝 Изменить реф. бонус",
                    callback_data=AdminCB(action="set_ref_pct", target_id=user_id).pack(),
                ),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=AdminCB(action="admin").pack())],
        ]
    )


def broadcast_audience_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Всем", callback_data=BroadcastCB(audience="all").pack()),
            ],
            [
                InlineKeyboardButton(
                    text="Активным",
                    callback_data=BroadcastCB(audience="active").pack(),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Отключённым",
                    callback_data=BroadcastCB(audience="inactive").pack(),
                ),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=AdminCB(action="admin").pack())],
        ]
    )


def topup_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="💰 Пополнить", callback_data=BalanceCB(action="topup").pack())]]
    )


def back_button(target: str = "main") -> InlineKeyboardButton:
    return InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action=target).pack())


def confirm_broadcast_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data=AdminCB(action="confirm_broadcast").pack()),
                InlineKeyboardButton(text="❌ Отмена", callback_data=AdminCB(action="cancel_broadcast").pack()),
            ]
        ]
    )
