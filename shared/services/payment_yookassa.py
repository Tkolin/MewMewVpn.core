"""YooKassa payment provider — REST API v3.

Docs: https://yookassa.ru/developers/api
"""

from __future__ import annotations

import logging
import uuid

import httpx

from shared.config import settings

logger = logging.getLogger(__name__)

YOOKASSA_API_URL = "https://api.yookassa.ru/v3"


async def create_yookassa_payment(
    amount: int,
    description: str = "Пополнение VPN",
    *,
    metadata: dict | None = None,
    return_url: str = "https://t.me/mewmewvpn_bot",
) -> tuple[str | None, str | None]:
    """Create a payment via YooKassa API.

    Returns (payment_id, confirmation_url) or (None, None) on error.
    """
    idempotency_key = uuid.uuid4().hex

    payload = {
        "amount": {
            "value": f"{amount}.00",
            "currency": "RUB",
        },
        "confirmation": {
            "type": "redirect",
            "return_url": return_url,
        },
        "capture": True,
        "description": description,
    }
    if metadata:
        payload["metadata"] = metadata

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{YOOKASSA_API_URL}/payments",
                json=payload,
                auth=(settings.yookassa_shop_id, settings.yookassa_secret_key),
                headers={"Idempotence-Key": idempotency_key},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()

            payment_id = data["id"]
            confirmation_url = data["confirmation"]["confirmation_url"]
            logger.info("YooKassa payment created: id=%s, amount=%s", payment_id, amount)
            return payment_id, confirmation_url

    except Exception:
        logger.exception("Failed to create YooKassa payment")
        return None, None


async def get_yookassa_payment(payment_id: str) -> dict | None:
    """Fetch payment details from YooKassa API."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{YOOKASSA_API_URL}/payments/{payment_id}",
                auth=(settings.yookassa_shop_id, settings.yookassa_secret_key),
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()
    except Exception:
        logger.exception("Failed to get YooKassa payment: id=%s", payment_id)
        return None


def verify_yookassa_notification(data: dict) -> bool:
    """Verify YooKassa webhook notification.

    YooKassa sends JSON webhooks. The recommended approach is to
    verify the payment status by fetching it from the API (done in the
    webhook handler).  Here we do a basic structure check.
    """
    event = data.get("event", "")
    obj = data.get("object", {})
    return event == "payment.succeeded" and obj.get("status") == "succeeded"
