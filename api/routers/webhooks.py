"""Payment webhook endpoints: POST /webhook/yookassa, POST /webhook/heleket."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.base import async_session_factory
from shared.models.payment import Payment
from shared.services.billing import process_successful_payment
from shared.services.log_bot import log_critical
from shared.services.payment_heleket import verify_heleket_callback
from shared.services.payment_yookassa import get_yookassa_payment, verify_yookassa_notification

router = APIRouter(prefix="/webhook", tags=["webhooks"])
logger = logging.getLogger(__name__)


async def _complete_payment(session: AsyncSession, payment: Payment, bot: object) -> None:
    """Mark payment as completed and process balance credit + referral."""
    payment.status = "completed"
    payment.completed_at = datetime.now(UTC)
    await session.flush()
    await process_successful_payment(session, bot, payment.user_id, payment.amount, payment.id)


@router.post("/yookassa")
async def yookassa_webhook(request: Request) -> dict:
    """YooKassa webhook notification handler.

    YooKassa sends JSON POST with payment event details.
    We verify by checking the event structure and confirming
    payment status via the YooKassa API.
    """
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON") from None

    if not verify_yookassa_notification(data):
        logger.info("YooKassa notification skipped: event=%s", data.get("event", ""))
        return {"ok": True, "message": "Event ignored"}

    payment_obj = data.get("object", {})
    yookassa_payment_id = payment_obj.get("id", "")

    if not yookassa_payment_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing payment id")

    # Verify payment status via API (recommended by YooKassa docs)
    verified = await get_yookassa_payment(yookassa_payment_id)
    if not verified or verified.get("status") != "succeeded":
        logger.warning("YooKassa payment not confirmed via API: id=%s", yookassa_payment_id)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Payment not confirmed")

    async with async_session_factory() as session:
        try:
            stmt = select(Payment).where(
                Payment.provider_payment_id == yookassa_payment_id,
                Payment.provider == "yookassa",
            )
            result = await session.execute(stmt)
            payment = result.scalar_one_or_none()

            if not payment:
                logger.warning("YooKassa payment not found: id=%s", yookassa_payment_id)
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")

            if payment.status == "completed":
                return {"ok": True, "message": "Already processed"}

            bot = request.app.state.bot
            await _complete_payment(session, payment, bot)
            await session.commit()

            logger.info("YooKassa payment completed: id=%s, amount=%s", yookassa_payment_id, payment.amount)
            return {"ok": True}

        except HTTPException:
            raise
        except Exception as exc:
            await session.rollback()
            logger.exception("Error processing YooKassa webhook: id=%s", yookassa_payment_id)
            await log_critical("webhook/yookassa", exc, extra=f"payment_id={yookassa_payment_id}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error") from None


@router.post("/heleket")
async def heleket_webhook(request: Request) -> dict:
    """Heleket crypto payment callback webhook."""
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON") from None

    if not verify_heleket_callback(data):
        logger.warning("Heleket callback not in completed status: %s", data.get("status"))
        return {"ok": True, "message": "Status not completed"}

    order_id = data.get("order_id", "")
    if not order_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing order_id")

    async with async_session_factory() as session:
        try:
            stmt = select(Payment).where(Payment.provider_payment_id == order_id, Payment.provider == "heleket")
            result = await session.execute(stmt)
            payment = result.scalar_one_or_none()

            if not payment:
                logger.warning("Heleket payment not found: order_id=%s", order_id)
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")

            if payment.status == "completed":
                return {"ok": True, "message": "Already processed"}

            bot = request.app.state.bot
            await _complete_payment(session, payment, bot)
            await session.commit()

            logger.info("Heleket payment completed: order_id=%s, amount=%s", order_id, payment.amount)
            return {"ok": True}

        except HTTPException:
            raise
        except Exception as exc:
            await session.rollback()
            logger.exception("Error processing Heleket webhook: order_id=%s", order_id)
            await log_critical("webhook/heleket", exc, extra=f"order_id={order_id}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error") from None
