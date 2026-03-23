from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import httpx
from remnawave import RemnawaveSDK
from remnawave.models import CreateUserRequestDto, UpdateUserRequestDto

logger = logging.getLogger(__name__)

_sdk: RemnawaveSDK | None = None


def get_sdk() -> RemnawaveSDK:
    """Return the singleton Remnawave SDK instance."""
    global _sdk
    if _sdk is None:
        from shared.config import settings

        _sdk = RemnawaveSDK(
            base_url=settings.remnawave_api_url,
            token=settings.remnawave_api_token,
        )
    return _sdk


async def create_vpn_user(
    username: str,
    *,
    hwid_device_limit: int = 1,
    telegram_id: int | None = None,
    tg_username: str | None = None,
    expire_at: datetime | None = None,
) -> tuple[str, str, str]:
    """Create a VPN user in Remnawave.

    Returns:
        Tuple of (uuid, short_uuid, subscription_url).
    """
    from shared.config import settings

    sdk = get_sdk()

    squad_uuid = settings.default_squad_uuid or None
    description = f"https://t.me/{tg_username}" if tg_username else None

    request = CreateUserRequestDto(
        username=username,
        expire_at=expire_at or (datetime.now(tz=UTC) + timedelta(days=36500)),
        hwid_device_limit=hwid_device_limit,
        telegram_id=telegram_id,
        active_internal_squads=[UUID(squad_uuid)] if squad_uuid else None,
        description=description,
    )
    response = await sdk.users.create_user(request)
    return response.uuid, response.short_uuid, response.subscription_url


async def get_user_by_username(username: str):
    """Get user info from Remnawave by username."""
    sdk = get_sdk()
    return await sdk.users.get_user_by_username(username)


async def get_user_by_uuid(uuid: str):
    """Get user info from Remnawave by UUID."""
    sdk = get_sdk()
    return await sdk.users.get_user_by_uuid(uuid)


async def disable_user(uuid: str) -> None:
    """Disable a VPN user (set status INACTIVE)."""
    sdk = get_sdk()
    await sdk.users.disable_user(uuid)


async def enable_user(uuid: str) -> None:
    """Enable a VPN user (set status ACTIVE)."""
    sdk = get_sdk()
    await sdk.users.enable_user(uuid)


async def update_device_limit(uuid: str, hwid_device_limit: int) -> None:
    """Update the HWID device limit for a user."""
    sdk = get_sdk()
    request = UpdateUserRequestDto(
        uuid=uuid,
        hwid_device_limit=hwid_device_limit,
    )
    await sdk.users.update_user(request)


async def update_user_expire(uuid: str, expire_at: datetime) -> None:
    """Update the expiration date for a user in Remnawave."""
    sdk = get_sdk()
    request = UpdateUserRequestDto(
        uuid=uuid,
        expire_at=expire_at,
    )
    await sdk.users.update_user(request)


async def delete_vpn_user(uuid: str) -> None:
    """Delete a VPN user from Remnawave."""
    sdk = get_sdk()
    await sdk.users.delete_user(uuid)


async def reset_traffic(uuid: str) -> None:
    """Reset traffic counter for a user."""
    sdk = get_sdk()
    await sdk.users.reset_user_traffic(uuid)


def build_subscription_url(short_uuid: str) -> str:
    """Build the full subscription URL for the user."""
    from shared.config import settings

    domain = settings.remnawave_sub_domain.rstrip("/")
    return f"https://{domain}/{short_uuid}"


async def get_user_devices(user_uuid: str) -> dict:
    """Get HWID devices for a user via Remnawave API."""
    from shared.config import settings

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{settings.remnawave_api_url}/api/hwid/devices/{user_uuid}",
            headers={"Authorization": f"Bearer {settings.remnawave_api_token}"},
        )
        resp.raise_for_status()
        return resp.json()["response"]


async def delete_user_device(hwid: str, user_uuid: str) -> None:
    """Delete a specific HWID device via Remnawave API."""
    from shared.config import settings

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.remnawave_api_url}/api/hwid/devices/delete",
            headers={"Authorization": f"Bearer {settings.remnawave_api_token}"},
            json={"hwid": hwid, "userUuid": user_uuid},
        )
        resp.raise_for_status()
