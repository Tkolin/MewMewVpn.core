from __future__ import annotations

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


# ── Callback Data Factories ──


class MenuCB(CallbackData, prefix="menu"):
    action: str


class BalanceCB(CallbackData, prefix="balance"):
    action: str
    amount: int = 0


class PaymentMethodCB(CallbackData, prefix="pay"):
    method: str
    amount: int


class DeviceCB(CallbackData, prefix="device"):
    action: str
    location_id: int = 0


class LocationCB(CallbackData, prefix="loc"):
    action: str
    location_id: int


class AdminCB(CallbackData, prefix="admin"):
    action: str
    target_id: int = 0


class BroadcastCB(CallbackData, prefix="broadcast"):
    audience: str


# ── Keyboards ──


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💰 Баланс", callback_data=MenuCB(action="balance").pack()
                ),
                InlineKeyboardButton(
                    text="🌍 Подключение", callback_data=MenuCB(action="connection").pack()
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📱 Устройства", callback_data=MenuCB(action="devices").pack()
                ),
                InlineKeyboardButton(
                    text="👤 Кабинет", callback_data=MenuCB(action="cabinet").pack()
                ),
            ],
        ]
    )


def balance_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пополнить", callback_data=BalanceCB(action="topup").pack()
                ),
                InlineKeyboardButton(
                    text="История", callback_data=BalanceCB(action="history").pack()
                ),
            ],
            [back_button()],
        ]
    )


def topup_amounts_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="100₽", callback_data=BalanceCB(action="amount", amount=100).pack()
                ),
                InlineKeyboardButton(
                    text="300₽", callback_data=BalanceCB(action="amount", amount=300).pack()
                ),
                InlineKeyboardButton(
                    text="500₽", callback_data=BalanceCB(action="amount", amount=500).pack()
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Своя сумма", callback_data=BalanceCB(action="custom").pack()
                ),
            ],
            [back_button()],
        ]
    )


def payment_method_kb(amount: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⭐ Stars",
                    callback_data=PaymentMethodCB(method="stars", amount=amount).pack(),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💳 YooMoney",
                    callback_data=PaymentMethodCB(method="yoomoney", amount=amount).pack(),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🪙 Крипта",
                    callback_data=PaymentMethodCB(method="heleket", amount=amount).pack(),
                ),
            ],
            [back_button()],
        ]
    )


def locations_kb(
    locations: list[tuple[int, str, str]], *, for_connection: bool = False
) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    for loc_id, name, flag in locations:
        action = "connect" if for_connection else "select"
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{flag} {name}",
                    callback_data=LocationCB(action=action, location_id=loc_id).pack(),
                )
            ]
        )
    buttons.append([back_button()])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def device_actions_kb(location_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить",
                    callback_data=DeviceCB(action="add", location_id=location_id).pack(),
                ),
                InlineKeyboardButton(
                    text="➖ Убрать",
                    callback_data=DeviceCB(action="remove", location_id=location_id).pack(),
                ),
            ],
            [back_button()],
        ]
    )


def device_location_select_kb(
    locations: list[tuple[int, str, str, int]], action: str
) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    for loc_id, name, flag, count in locations:
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{flag} {name} — {count} устр.",
                    callback_data=DeviceCB(action=action, location_id=loc_id).pack(),
                )
            ]
        )
    buttons.append([back_button()])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def connection_device_kb(
    devices: list[tuple[int, str, str, int]],
) -> InlineKeyboardMarkup:
    """devices: list of (location_id, name, flag, ip_limit)"""
    buttons: list[list[InlineKeyboardButton]] = []
    for loc_id, name, flag, ip_limit in devices:
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{flag} {name} — {ip_limit} устр.",
                    callback_data=LocationCB(action="key", location_id=loc_id).pack(),
                ),
            ]
        )
    buttons.append([back_button()])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cabinet_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🤝 Рефералы", callback_data=MenuCB(action="referral").pack()
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📊 История списаний",
                    callback_data=BalanceCB(action="billing_history").pack(),
                ),
            ],
            [back_button()],
        ]
    )


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👥 Юзеры", callback_data=AdminCB(action="users").pack()
                ),
                InlineKeyboardButton(
                    text="📢 Рассылка", callback_data=AdminCB(action="broadcast").pack()
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🌍 Локации", callback_data=AdminCB(action="locations").pack()
                ),
                InlineKeyboardButton(
                    text="⏸ Пауза списания",
                    callback_data=AdminCB(action="toggle_billing").pack(),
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
                    text="📝 Изменить реф. %",
                    callback_data=AdminCB(action="set_ref_pct", target_id=user_id).pack(),
                ),
            ],
            [back_button("admin")],
        ]
    )


def broadcast_audience_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Всем", callback_data=BroadcastCB(audience="all").pack()
                ),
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
            [back_button("admin")],
        ]
    )


def admin_location_kb(location_id: int, is_available: bool) -> InlineKeyboardMarkup:
    toggle_text = "❌ Отключить" if is_available else "✅ Включить"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=toggle_text,
                    callback_data=AdminCB(
                        action="toggle_location", target_id=location_id
                    ).pack(),
                ),
            ],
            [back_button("admin")],
        ]
    )


def topup_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💰 Пополнить", callback_data=BalanceCB(action="topup").pack()
                )
            ]
        ]
    )


def back_button(target: str = "main") -> InlineKeyboardButton:
    return InlineKeyboardButton(text="◀️ Назад", callback_data=MenuCB(action=target).pack())


def confirm_broadcast_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да", callback_data=AdminCB(action="confirm_broadcast").pack()
                ),
                InlineKeyboardButton(
                    text="❌ Отмена", callback_data=AdminCB(action="cancel_broadcast").pack()
                ),
            ]
        ]
    )
