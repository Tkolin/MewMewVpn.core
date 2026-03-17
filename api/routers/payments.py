"""Payment endpoints: POST /payments/create."""

from __future__ import annotations

import logging
import uuid
from decimal import Decimal

import httpx
from fastapi import APIRouter, HTTPException, status

from api.deps import CurrentUser, SessionDep
from api.schemas import CreatePaymentRequest, CreatePaymentResponse
from shared.config import settings
from shared.models.payment import Payment
from shared.services.payment_heleket import create_heleket_invoice
from shared.services.payment_stars import rub_to_stars
from shared.services.payment_yoomoney import create_yoomoney_payment_url, generate_payment_label

router = APIRouter(prefix="/payments", tags=["payments"])
logger = logging.getLogger(__name__)


@router.post("/create", response_model=CreatePaymentResponse)
async def create_payment(body: CreatePaymentRequest, user: CurrentUser, session: SessionDep) -> CreatePaymentResponse:
    amount = body.amount
    provider = body.provider

    if provider == "stars":
        stars_count = rub_to_stars(amount)
        # Create invoice link via Bot API so MiniApp can open it
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{settings.bot_token}/createInvoiceLink",
                json={
                    "title": "Пополнение баланса VPN",
                    "description": f"Пополнение на {amount}₽ ({stars_count} ⭐)",
                    "payload": f"topup:{amount}",
                    "currency": "XTR",
                    "prices": [{"label": "VPN баланс", "amount": stars_count}],
                },
            )
            data = resp.json()
            if not data.get("ok"):
                logger.error("Failed to create invoice link: %s", data)
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Ошибка создания инвойса",
                )
            invoice_url = data["result"]
        return CreatePaymentResponse(invoice_url=invoice_url)

    if provider == "yoomoney":
        label = generate_payment_label(user.id, amount)

        payment = Payment(
            user_id=user.id,
            amount=Decimal(str(amount)),
            provider="yoomoney",
            provider_payment_id=label,
            status="pending",
        )
        session.add(payment)
        await session.flush()

        url = create_yoomoney_payment_url(amount, label)
        return CreatePaymentResponse(payment_url=url)

    if provider == "heleket":
        order_id = f"vpn_{user.id}_{uuid.uuid4().hex[:8]}"

        payment = Payment(
            user_id=user.id,
            amount=Decimal(str(amount)),
            provider="heleket",
            provider_payment_id=order_id,
            status="pending",
        )
        session.add(payment)
        await session.flush()

        payment_url = await create_heleket_invoice(Decimal(str(amount)), order_id)
        if not payment_url:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Ошибка создания платежа",
            )
        return CreatePaymentResponse(payment_url=payment_url)

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown provider: {provider}")
