from __future__ import annotations

import hashlib
import logging
import uuid
from decimal import Decimal

import httpx

from bot.config import settings

logger = logging.getLogger(__name__)

YOOMONEY_QUICKPAY_URL = "https://yoomoney.ru/quickpay/confirm.xml"


def create_yoomoney_payment_url(amount: int, label: str) -> str:
    params = {
        "receiver": settings.yoomoney_wallet,
        "quickpay-form": "shop",
        "targets": "Пополнение VPN",
        "paymentType": "SB",
        "sum": str(amount),
        "label": label,
    }
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{YOOMONEY_QUICKPAY_URL}?{query}"


def generate_payment_label(user_id: int, amount: int) -> str:
    return f"vpn_{user_id}_{amount}_{uuid.uuid4().hex[:8]}"


def verify_yoomoney_notification(data: dict[str, str]) -> bool:
    check_fields = [
        data.get("notification_type", ""),
        data.get("operation_id", ""),
        data.get("amount", ""),
        data.get("currency", ""),
        data.get("datetime", ""),
        data.get("sender", ""),
        data.get("codepro", ""),
        settings.yoomoney_secret,
        data.get("label", ""),
    ]
    check_string = "&".join(check_fields)
    sha1_hash = hashlib.sha1(check_string.encode()).hexdigest()
    return sha1_hash == data.get("sha1_hash", "")


def parse_yoomoney_label(label: str) -> tuple[int, int] | None:
    """Parse label like vpn_123_500_abcd1234 -> (user_id=123, amount=500)"""
    parts = label.split("_")
    if len(parts) >= 3 and parts[0] == "vpn":
        try:
            return int(parts[1]), int(parts[2])
        except ValueError:
            return None
    return None
