"""User endpoints: GET /user/me, GET /user/connection, GET /user/vpn-status, POST /user/add-ip, POST /user/remove-ip, POST /user/cancel-remove-ip."""

from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from api.deps import CurrentUser, SessionDep
from api.schemas import UserConnectionResponse, UserResponse, VpnStatusResponse
from shared.config import settings
from shared.models.user import User
from shared.services.remnawave import build_subscription_url, get_user_by_uuid, update_device_limit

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
        pending_ip_removal=user.pending_ip_removal,
        daily_cost=float(daily_cost),
        days_left=days_left,
        referrals_count=referrals_count,
    )


@router.get("/connection", response_model=UserConnectionResponse)
async def get_connection(user: CurrentUser, session: SessionDep) -> UserConnectionResponse:
    subscription_url = build_subscription_url(user.short_uuid) if user.short_uuid else ""

    return UserConnectionResponse(
        subscription_url=subscription_url,
    )


@router.get("/vpn-status", response_model=VpnStatusResponse)
async def get_vpn_status(user: CurrentUser, session: SessionDep) -> VpnStatusResponse:
    """Fetch real-time VPN info from Remnawave panel."""
    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
    except Exception:
        logger.exception("Failed to fetch user from Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    used_bytes = 0
    if hasattr(rw_user, "user_traffic") and rw_user.user_traffic:
        used_bytes = getattr(rw_user.user_traffic, "used_traffic_bytes", 0) or 0

    online_at = None
    if hasattr(rw_user, "online_at") and rw_user.online_at:
        online_at = str(rw_user.online_at)

    rw_status = "unknown"
    if hasattr(rw_user, "status") and rw_user.status:
        rw_status = str(rw_user.status)

    return VpnStatusResponse(
        status=rw_status,
        used_traffic_bytes=used_bytes,
        online_at=online_at,
        hwid_device_limit=getattr(rw_user, "hwid_device_limit", user.ip_limit) or user.ip_limit,
    )


@router.post("/add-ip")
async def add_ip(user: CurrentUser, session: SessionDep) -> dict:
    price = Decimal(str(settings.device_price_per_day))
    if user.balance < price:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Недостаточно средств")

    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    new_limit = user.ip_limit + 1

    try:
        await update_device_limit(user.remnawave_uuid, new_limit)
    except Exception:
        logger.exception("Failed to update device limit in Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    user.ip_limit = new_limit
    user.balance -= price
    await session.flush()
    return {"ok": True, "ip_limit": new_limit}


@router.post("/remove-ip")
async def remove_ip(user: CurrentUser, session: SessionDep) -> dict:
    """Mark one IP slot for pending removal (will be removed at end of day)."""
    active_slots = user.ip_limit - user.pending_ip_removal
    if active_slots <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Минимум 1 устройство")

    user.pending_ip_removal += 1
    await session.flush()
    return {"ok": True, "ip_limit": user.ip_limit, "pending_ip_removal": user.pending_ip_removal}


@router.post("/cancel-remove-ip")
async def cancel_remove_ip(user: CurrentUser, session: SessionDep) -> dict:
    """Cancel a pending IP slot removal."""
    if user.pending_ip_removal <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет отложенных удалений")

    user.pending_ip_removal -= 1
    await session.flush()
    return {"ok": True, "ip_limit": user.ip_limit, "pending_ip_removal": user.pending_ip_removal}
