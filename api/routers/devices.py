"""Device endpoints: POST /devices/add, POST /devices/remove."""

from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from api.deps import CurrentUser, SessionDep
from api.schemas import DeviceRequest
from shared.config import settings
from shared.models.device import Device
from shared.models.location import Location
from shared.services.marzban import get_marzban_client

router = APIRouter(prefix="/devices", tags=["devices"])
logger = logging.getLogger(__name__)


@router.post("/add")
async def add_device(body: DeviceRequest, user: CurrentUser, session: SessionDep) -> dict:
    if user.balance < Decimal(str(settings.device_price_per_day)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Недостаточно средств")

    device_stmt = select(Device).where(Device.user_id == user.id, Device.location_id == body.location_id)
    device_result = await session.execute(device_stmt)
    device = device_result.scalar_one_or_none()

    if not device:
        # Auto-create connection for this location
        loc_stmt = select(Location).where(Location.id == body.location_id, Location.is_available.is_(True))
        loc_result = await session.execute(loc_stmt)
        location = loc_result.scalar_one_or_none()
        if not location:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Локация не найдена")

        marzban_username = f"u{user.id}_{location.id}"
        client = get_marzban_client(location.marzban_url, location.marzban_username, location.marzban_password)

        try:
            marzban_user = await client.create_user(marzban_username, ip_limit=1)
        except Exception:
            logger.exception("Failed to create Marzban user %s", marzban_username)
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

        links = marzban_user.get("links", [])
        device = Device(
            user_id=user.id,
            location_id=location.id,
            marzban_username=marzban_username,
            subscription_url=marzban_user.get("subscription_url"),
            vless_link=links[0] if links else None,
            ip_limit=1,
        )
        session.add(device)
        await session.flush()
        return {"ok": True, "ip_limit": 1}

    # Existing device — increment ip_limit
    loc_stmt = select(Location).where(Location.id == body.location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one()

    new_limit = device.ip_limit + 1
    client = get_marzban_client(location.marzban_url, location.marzban_username, location.marzban_password)

    try:
        await client.set_ip_limit(device.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    device.ip_limit = new_limit
    await session.flush()
    return {"ok": True, "ip_limit": new_limit}


@router.post("/remove")
async def remove_device(body: DeviceRequest, user: CurrentUser, session: SessionDep) -> dict:
    device_stmt = select(Device).where(Device.user_id == user.id, Device.location_id == body.location_id)
    device_result = await session.execute(device_stmt)
    device = device_result.scalar_one_or_none()

    if not device or device.ip_limit <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нечего убирать")

    loc_stmt = select(Location).where(Location.id == body.location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one()

    new_limit = device.ip_limit - 1
    client = get_marzban_client(location.marzban_url, location.marzban_username, location.marzban_password)

    try:
        await client.set_ip_limit(device.marzban_username, new_limit)
    except Exception:
        logger.exception("Failed to update ip_limit in Marzban")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Ошибка VPN-сервера") from None

    device.ip_limit = new_limit
    await session.flush()
    return {"ok": True, "ip_limit": new_limit}
