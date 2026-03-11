"""Payment webhook endpoints: POST /webhook/yoomoney, POST /webhook/heleket."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.base import async_session_factory
from shared.models.payment import Payment
from shared.services.billing import process_successful_payment
from shared.services.payment_heleket import verify_heleket_callback
from shared.services.payment_yoomoney import parse_yoomoney_label, verify_yoomoney_notification

router = APIRouter(prefix="/webhook", tags=["webhooks"])
logger = logging.getLogger(__name__)


async def _complete_payment(session: AsyncSession, payment: Payment, bot: object) -> None:
    """Mark payment as completed and process balance credit + referral."""
    payment.status = "completed"
    payment.completed_at = datetime.now(UTC)
    await session.flush()
    await process_successful_payment(session, bot, payment.user_id, payment.amount, payment.id)


@router.post("/yoomoney")
async def yoomoney_webhook(request: Request) -> dict:
    """YooMoney HTTP notification webhook.

    YooMoney sends form-encoded POST with payment details.
    """
    form_data = await request.form()
    data = {k: str(v) for k, v in form_data.items()}

    if not verify_yoomoney_notification(data):
        logger.warning("Invalid YooMoney notification signature")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid signature")

    label = data.get("label", "")
    if not label:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing label")

    parsed = parse_yoomoney_label(label)
    if not parsed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid label format")

    async with async_session_factory() as session:
        try:
            stmt = select(Payment).where(Payment.provider_payment_id == label, Payment.provider == "yoomoney")
            result = await session.execute(stmt)
            payment = result.scalar_one_or_none()

            if not payment:
                logger.warning("YooMoney payment not found: label=%s", label)
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")

            if payment.status == "completed":
                return {"ok": True, "message": "Already processed"}

            bot = request.app.state.bot
            await _complete_payment(session, payment, bot)
            await session.commit()

            logger.info("YooMoney payment completed: label=%s, amount=%s", label, payment.amount)
            return {"ok": True}

        except HTTPException:
            raise
        except Exception:
            await session.rollback()
            logger.exception("Error processing YooMoney webhook: label=%s", label)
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
        except Exception:
            await session.rollback()
            logger.exception("Error processing Heleket webhook: order_id=%s", order_id)
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal error") from None
