from __future__ import annotations

import logging
from decimal import Decimal

import httpx

from shared.config import settings

logger = logging.getLogger(__name__)

HELEKET_API_URL = "https://new-pay.heleket.com"


async def create_heleket_invoice(
    amount: Decimal,
    order_id: str,
    currency: str = "USDT",
) -> str | None:
    """Create a Heleket crypto payment invoice. Returns payment URL or None on error."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(
                f"{HELEKET_API_URL}/api/v1/invoice",
                json={
                    "merchant_id": settings.heleket_merchant_id,
                    "amount": str(amount),
                    "currency": currency,
                    "order_id": order_id,
                    "callback_url": settings.heleket_webhook_url,
                },
                headers={"Authorization": f"Bearer {settings.heleket_api_key}"},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("payment_url") or data.get("url")
        except Exception:
            logger.exception("Failed to create Heleket invoice for order %s", order_id)
            return None


def verify_heleket_callback(data: dict) -> bool:
    """Verify Heleket webhook callback. Returns True if status is completed."""
    return data.get("status") in ("paid", "completed", "success")
