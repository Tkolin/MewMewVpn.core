"""User endpoints: GET /user/me, GET /user/connection, POST /user/add-ip, POST /user/remove-ip."""

from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from api.deps import CurrentUser, SessionDep
from api.schemas import UserConnectionResponse, UserResponse
from shared.config import settings
from shared.models.user import User
from shared.services.marzban import get_default_client

router = APIRouter(prefix="/user", tags=["user"])
logger = logging.getLogger(__name__)


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser, session: SessionDep) -> UserResponse:
    daily_cost = user.ip_limit * settings.device_price_per_day
    days_left = int(user.balance / daily_cost) if daily_cost > 0 else 0

    # Referrals count
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    referrals_count = ref_count_result.scalar() or 0

    status_str = "active" if user.ip_limit > 0 else "inactive"

    return UserResponse(
        balance=float(user.balance),
        status=status_str,
        ip_limit=user.ip_limit,
        daily_cost=float(daily_cost),
        days_left=days_left,
        referrals_count=referrals_count,
    )


@router.get("/connection", response_model=UserConnectionResponse)
async def get_connection(user: CurrentUser, session: SessionDep) -> UserConnectionResponse:
    vless_link = user.vless_link or ""
    subscription_url = ""

    if user.subscription_url:
        subscription_url = settings.marzban_default_url.rstrip("/") + user.subscription_url

    return UserConnectionResponse(
        vless_link=vless_link,
        subscription_url=subscription_url,
    )


@router.post("/add-ip")
async def add_ip(user: CurrentUser, session: SessionDep) -> dict:
    if user.balance < Decimal(str(settings.device_price_per_day)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Недостаточно средств")

    if not user.marzban_username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    new_limit = user.ip_limit + 1
    client = get_default_client()

    try:
        await client.set_ip_limit(user.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    user.ip_limit = new_limit
    await session.flush()
    return {"ok": True, "ip_limit": new_limit}


@router.post("/remove-ip")
async def remove_ip(user: CurrentUser, session: SessionDep) -> dict:
    if user.ip_limit <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Минимум 1 IP")

    if not user.marzban_username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    new_limit = user.ip_limit - 1
    client = get_default_client()

    try:
        await client.set_ip_limit(user.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    user.ip_limit = new_limit
    await session.flush()
    return {"ok": True, "ip_limit": new_limit}
