from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Bot
from aiogram.types import LabeledPrice

from shared.config import settings

logger = logging.getLogger(__name__)


def stars_to_rub(stars: int) -> Decimal:
    return Decimal(str(stars)) * Decimal(str(settings.stars_to_rub_rate))


def rub_to_stars(rub: int) -> int:
    return max(1, int(rub / settings.stars_to_rub_rate))


async def send_stars_invoice(
    bot: Bot,
    chat_id: int,
    amount_rub: int,
) -> None:
    stars_amount = rub_to_stars(amount_rub)
    await bot.send_invoice(
        chat_id=chat_id,
        title="Пополнение баланса VPN",
        description=f"Пополнение на {amount_rub}₽ ({stars_amount} ⭐)",
        payload=f"topup:{amount_rub}",
        currency="XTR",
        prices=[LabeledPrice(label="VPN баланс", amount=stars_amount)],
    )
