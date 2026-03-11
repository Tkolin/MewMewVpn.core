"""User endpoints: GET /user/me, GET /user/connection."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from api.deps import CurrentUser, SessionDep
from api.schemas import LocationOut, UserConnectionResponse, UserResponse
from shared.config import settings
from shared.models.device import Device
from shared.models.location import Location
from shared.models.user import User

router = APIRouter(prefix="/user", tags=["user"])


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser, session: SessionDep) -> UserResponse:
    device_stmt = select(Device).where(Device.user_id == user.id)
    device_result = await session.execute(device_stmt)
    devices = list(device_result.scalars().all())

    devices_count = sum(d.ip_limit for d in devices)
    daily_cost = devices_count * settings.device_price_per_day
    days_left = int(user.balance / daily_cost) if daily_cost > 0 else 0

    # Referrals count
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    referrals_count = ref_count_result.scalar() or 0

    status = "active" if devices_count > 0 else "inactive"

    return UserResponse(
        balance=float(user.balance),
        status=status,
        devices_count=devices_count,
        daily_cost=float(daily_cost),
        days_left=days_left,
        referrals_count=referrals_count,
    )


@router.get("/connection", response_model=UserConnectionResponse)
async def get_connection(user: CurrentUser, session: SessionDep) -> UserConnectionResponse:
    device_stmt = select(Device).where(Device.user_id == user.id, Device.ip_limit > 0)
    device_result = await session.execute(device_stmt)
    devices = list(device_result.scalars().all())

    vless_link = ""
    subscription_url = ""

    if devices:
        first = devices[0]
        loc = first.location
        if loc and first.subscription_url:
            subscription_url = loc.marzban_url.rstrip("/") + first.subscription_url
        if first.vless_link:
            vless_link = first.vless_link

    # All available locations
    loc_stmt = select(Location).where(Location.is_available.is_(True))
    loc_result = await session.execute(loc_stmt)
    locations = [LocationOut(id=loc.id, name=loc.name, flag=loc.flag) for loc in loc_result.scalars().all()]

    return UserConnectionResponse(
        vless_link=vless_link,
        subscription_url=subscription_url,
        locations=locations,
    )
