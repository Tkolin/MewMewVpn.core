"""Test that create_vpn_user passes default_squad_uuid to Remnawave SDK."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch
from uuid import UUID

import pytest


@pytest.mark.asyncio
async def test_create_vpn_user_passes_default_squad_uuid():
    """create_vpn_user должен передавать default_squad_uuid как active_internal_squads в SDK."""
    fake_squad_uuid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"

    mock_response = AsyncMock()
    mock_response.uuid = "new-uuid"
    mock_response.short_uuid = "short"
    mock_response.subscription_url = "https://sub.example.com/short"

    mock_sdk = AsyncMock()
    mock_sdk.users.create_user.return_value = mock_response

    with (
        patch("shared.services.remnawave.get_sdk", return_value=mock_sdk),
        patch("shared.config.settings") as mock_settings,
    ):
        mock_settings.default_squad_uuid = fake_squad_uuid

        from shared.services.remnawave import create_vpn_user

        await create_vpn_user("testuser", hwid_device_limit=1, telegram_id=12345)

    mock_sdk.users.create_user.assert_called_once()
    request_dto = mock_sdk.users.create_user.call_args[0][0]
    assert request_dto.active_internal_squads == [UUID(fake_squad_uuid)]


@pytest.mark.asyncio
async def test_create_vpn_user_squad_uuid_none_when_empty():
    """Если default_squad_uuid пуст, active_internal_squads должен быть None."""
    mock_response = AsyncMock()
    mock_response.uuid = "new-uuid"
    mock_response.short_uuid = "short"
    mock_response.subscription_url = "https://sub.example.com/short"

    mock_sdk = AsyncMock()
    mock_sdk.users.create_user.return_value = mock_response

    with (
        patch("shared.services.remnawave.get_sdk", return_value=mock_sdk),
        patch("shared.config.settings") as mock_settings,
    ):
        mock_settings.default_squad_uuid = ""

        from shared.services.remnawave import create_vpn_user

        await create_vpn_user("testuser", hwid_device_limit=1, telegram_id=12345)

    mock_sdk.users.create_user.assert_called_once()
    request_dto = mock_sdk.users.create_user.call_args[0][0]
    assert request_dto.active_internal_squads is None
