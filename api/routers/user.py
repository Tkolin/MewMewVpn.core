"""User endpoints for device management via Remnawave HWID API."""

from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from api.deps import CurrentUser, SessionDep
from api.schemas import (
    DeviceResponse,
    DevicesListResponse,
    RemoveDeviceRequest,
    UserConnectionResponse,
    UserResponse,
    VpnStatusResponse,
)
from shared.config import settings
from shared.models.pending_device_removal import PendingDeviceRemoval
from shared.models.user import User
from shared.services.billing import calc_expire_at
from shared.services.remnawave import (
    build_subscription_url,
    get_user_by_uuid,
    get_user_devices,
    update_device_limit,
    update_user_expire,
)

router = APIRouter(prefix="/user", tags=["user"])
logger = logging.getLogger(__name__)


def _build_device_response(device: dict, pending_hwids: set[str]) -> DeviceResponse:
    return DeviceResponse(
        hwid=device.get("hwid", ""),
        platform=device.get("platform", "unknown"),
        os_version=device.get("osVersion", ""),
        device_model=device.get("deviceModel", ""),
        user_agent=device.get("userAgent", ""),
        created_at=device.get("createdAt", ""),
        updated_at=device.get("updatedAt", ""),
        pending_removal=device.get("hwid", "") in pending_hwids,
    )


async def _get_pending_hwids(session: SessionDep, user_id: int) -> set[str]:
    stmt = select(PendingDeviceRemoval.hwid).where(PendingDeviceRemoval.user_id == user_id)
    result = await session.execute(stmt)
    return {row[0] for row in result.all()}


async def _get_pending_count(session: SessionDep, user_id: int) -> int:
    stmt = select(func.count()).select_from(PendingDeviceRemoval).where(PendingDeviceRemoval.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar() or 0


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser, session: SessionDep) -> UserResponse:
    # Get device limit from Remnawave
    device_limit = 1
    device_count = 0
    if user.remnawave_uuid:
        try:
            rw_user = await get_user_by_uuid(user.remnawave_uuid)
            device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
        except Exception:
            logger.warning("Failed to fetch Remnawave user for /me")

        try:
            devices_data = await get_user_devices(user.remnawave_uuid)
            device_count = devices_data.get("total", 0)
        except Exception:
            logger.warning("Failed to fetch devices for /me")

    pending_count = await _get_pending_count(session, user.id)

    effective_limit = max(1, device_limit - pending_count)
    daily_cost = effective_limit * settings.device_price_per_day
    days_left = int(user.balance / daily_cost) if daily_cost > 0 else 0

    # Referrals count
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    referrals_count = ref_count_result.scalar() or 0

    status_str = "active" if device_limit > 0 else "inactive"

    return UserResponse(
        balance=float(user.balance),
        status=status_str,
        device_limit=device_limit,
        device_count=device_count,
        pending_removals_count=pending_count,
        daily_cost=float(daily_cost),
        days_left=days_left,
        referrals_count=referrals_count,
    )


@router.get("/connection", response_model=UserConnectionResponse)
async def get_connection(user: CurrentUser, session: SessionDep) -> UserConnectionResponse:
    subscription_url = build_subscription_url(user.short_uuid) if user.short_uuid else ""
    return UserConnectionResponse(subscription_url=subscription_url)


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

    device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1

    # Fetch devices
    devices: list[DeviceResponse] = []
    try:
        devices_data = await get_user_devices(user.remnawave_uuid)
        pending_hwids = await _get_pending_hwids(session, user.id)
        devices = [_build_device_response(d, pending_hwids) for d in devices_data.get("devices", [])]
    except Exception:
        logger.warning("Failed to fetch HWID devices for vpn-status")

    return VpnStatusResponse(
        status=rw_status,
        used_traffic_bytes=used_bytes,
        online_at=online_at,
        device_limit=device_limit,
        devices=devices,
    )


@router.get("/devices", response_model=DevicesListResponse)
async def get_devices(user: CurrentUser, session: SessionDep) -> DevicesListResponse:
    """Get user's HWID devices from Remnawave."""
    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        device_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        logger.exception("Failed to fetch user from Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    try:
        devices_data = await get_user_devices(user.remnawave_uuid)
    except Exception:
        logger.exception("Failed to fetch devices from Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    pending_hwids = await _get_pending_hwids(session, user.id)
    devices = [_build_device_response(d, pending_hwids) for d in devices_data.get("devices", [])]

    return DevicesListResponse(devices=devices, device_limit=device_limit)


@router.post("/add-device")
async def add_device(user: CurrentUser, session: SessionDep) -> dict:
    """Add a new device slot. Charges device_price_per_day immediately."""
    price = Decimal(str(settings.device_price_per_day))
    if user.balance < price:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Недостаточно средств")

    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    # Get current state from Remnawave
    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        current_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        logger.exception("Failed to fetch Remnawave user")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    try:
        devices_data = await get_user_devices(user.remnawave_uuid)
        device_count = devices_data.get("total", 0)
    except Exception:
        logger.exception("Failed to fetch devices from Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    # Block if previous slot not yet occupied
    if device_count < current_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Подключите предыдущее устройство перед добавлением нового",
        )

    new_limit = current_limit + 1

    try:
        await update_device_limit(user.remnawave_uuid, new_limit)
    except Exception:
        logger.exception("Failed to update device limit in Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    user.balance -= price
    await session.flush()

    # Recalculate expire_at with new device count
    daily_charge = Decimal(str(new_limit)) * price
    new_expire = calc_expire_at(user.balance, daily_charge)
    try:
        await update_user_expire(user.remnawave_uuid, new_expire)
    except Exception:
        logger.exception("Failed to update expire_at after add-device for user %d", user.id)

    return {"ok": True, "device_limit": new_limit}


@router.post("/remove-device")
async def remove_device(user: CurrentUser, session: SessionDep, body: RemoveDeviceRequest) -> dict:
    """Schedule a specific device for removal (processed at midnight)."""
    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    # Get current state
    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        current_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        logger.exception("Failed to fetch Remnawave user")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    if current_limit <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Минимум 1 устройство")

    # Check device exists
    try:
        devices_data = await get_user_devices(user.remnawave_uuid)
        device_hwids = {d["hwid"] for d in devices_data.get("devices", [])}
    except Exception:
        logger.exception("Failed to fetch devices")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    if body.hwid not in device_hwids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Устройство не найдено")

    # Check not already pending
    existing = await session.execute(
        select(PendingDeviceRemoval).where(
            PendingDeviceRemoval.user_id == user.id,
            PendingDeviceRemoval.hwid == body.hwid,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Устройство уже в очереди на удаление")

    # Find device info
    device_info = next((d for d in devices_data.get("devices", []) if d["hwid"] == body.hwid), {})

    pending = PendingDeviceRemoval(
        user_id=user.id,
        hwid=body.hwid,
        device_model=device_info.get("deviceModel"),
        platform=device_info.get("platform"),
    )
    session.add(pending)
    await session.flush()

    return {"ok": True}


@router.post("/cancel-pending-device")
async def cancel_pending_device(user: CurrentUser, session: SessionDep) -> dict:
    """Cancel an unoccupied device slot and refund the cost."""
    if not user.remnawave_uuid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Подключение не создано")

    # Get current state
    try:
        rw_user = await get_user_by_uuid(user.remnawave_uuid)
        current_limit = getattr(rw_user, "hwid_device_limit", 1) or 1
    except Exception:
        logger.exception("Failed to fetch Remnawave user")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    try:
        devices_data = await get_user_devices(user.remnawave_uuid)
        device_count = devices_data.get("total", 0)
    except Exception:
        logger.exception("Failed to fetch devices")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    if device_count >= current_limit:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет незанятых слотов для отмены")

    if current_limit <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Минимум 1 устройство")

    new_limit = current_limit - 1

    try:
        await update_device_limit(user.remnawave_uuid, new_limit)
    except Exception:
        logger.exception("Failed to update device limit in Remnawave")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    # Refund
    user.balance += Decimal(str(settings.device_price_per_day))
    await session.flush()

    # Recalculate expire_at with reduced device count
    price = Decimal(str(settings.device_price_per_day))
    daily_charge = Decimal(str(new_limit)) * price
    new_expire = calc_expire_at(user.balance, daily_charge)
    try:
        await update_user_expire(user.remnawave_uuid, new_expire)
    except Exception:
        logger.exception("Failed to update expire_at after cancel-pending for user %d", user.id)

    return {"ok": True, "device_limit": new_limit}


@router.post("/cancel-remove-device")
async def cancel_remove_device(user: CurrentUser, session: SessionDep, body: RemoveDeviceRequest) -> dict:
    """Cancel a pending device removal."""
    stmt = select(PendingDeviceRemoval).where(
        PendingDeviceRemoval.user_id == user.id,
        PendingDeviceRemoval.hwid == body.hwid,
    )
    result = await session.execute(stmt)
    pending = result.scalar_one_or_none()
    if not pending:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Отложенное удаление не найдено")

    await session.delete(pending)
    await session.flush()

    return {"ok": True}
