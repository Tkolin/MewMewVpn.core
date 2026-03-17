"""API endpoint tests for refactored device management."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from api.routers import payments, user, webhooks
from shared.models.user import User


def _create_test_app(override_user: User | None = None, override_session: AsyncSession | None = None) -> FastAPI:
    """Create a minimal FastAPI app with dependency overrides for testing."""
    app = FastAPI()
    app.include_router(user.router, prefix="/api")
    app.include_router(payments.router, prefix="/api")
    app.include_router(webhooks.router, prefix="/api")

    from api.deps import get_current_user, get_session

    if override_session is not None:

        async def _session_override():
            yield override_session

        app.dependency_overrides[get_session] = _session_override

    if override_user is not None:

        async def _user_override():
            return override_user

        app.dependency_overrides[get_current_user] = _user_override

    return app


def _mock_rw_user(hwid_device_limit: int = 2):
    """Create a mock Remnawave user object."""
    rw = AsyncMock()
    rw.hwid_device_limit = hwid_device_limit
    rw.status = "ACTIVE"
    rw.user_traffic = AsyncMock()
    rw.user_traffic.used_traffic_bytes = 1024 * 1024 * 500
    rw.online_at = "2026-03-14T12:00:00Z"
    return rw


def _mock_devices_response(total: int = 2, devices: list | None = None):
    """Create a mock HWID devices API response."""
    if devices is None:
        devices = [
            {
                "hwid": f"device{i}",
                "platform": "iOS",
                "osVersion": "17",
                "deviceModel": f"iPhone {i}",
                "userAgent": "",
                "createdAt": "",
                "updatedAt": "",
            }
            for i in range(total)
        ]
    return {"total": len(devices), "devices": devices}


class TestGetMe:
    """GET /api/user/me."""

    @pytest.mark.asyncio
    async def test_returns_user_data(self, session: AsyncSession, sample_user: User):
        """Returns correct user fields: balance, status, device_limit, daily_cost, days_left."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("api.routers.user.get_user_devices", new_callable=AsyncMock, return_value=_mock_devices_response(2)),
            TestClient(app) as client,
        ):
            resp = client.get("/api/user/me")

        assert resp.status_code == 200
        data = resp.json()
        assert data["balance"] == 100.0
        assert data["status"] == "active"
        assert data["device_limit"] == 2
        assert data["device_count"] == 2
        assert data["daily_cost"] == 10.0  # 2 * 5
        assert data["days_left"] == 10  # 100 / 10


class TestAddDevice:
    """POST /api/user/add-device."""

    @pytest.mark.asyncio
    async def test_add_device_success(self, session: AsyncSession, sample_user: User):
        """Sufficient balance, all slots filled → device_limit increases, balance charged."""
        app = _create_test_app(override_user=sample_user, override_session=session)
        initial_balance = float(sample_user.balance)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("api.routers.user.get_user_devices", new_callable=AsyncMock, return_value=_mock_devices_response(2)),
            patch("api.routers.user.update_device_limit", new_callable=AsyncMock) as mock_update,
            TestClient(app) as client,
        ):
            resp = client.post("/api/user/add-device")

        assert resp.status_code == 200
        assert resp.json()["device_limit"] == 3
        mock_update.assert_called_once_with("550e8400-e29b-41d4-a716-446655440000", 3)
        assert float(sample_user.balance) == initial_balance - 5

    @pytest.mark.asyncio
    async def test_add_device_insufficient_balance(self, session: AsyncSession, sample_user: User):
        """Balance < device_price_per_day → 400 error."""
        sample_user.balance = Decimal("3")
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/add-device")

        assert resp.status_code == 400
        assert "Недостаточно средств" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_add_device_no_remnawave_uuid(self, session: AsyncSession, sample_user: User):
        """No Remnawave UUID → 400 error."""
        sample_user.remnawave_uuid = None
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/add-device")

        assert resp.status_code == 400
        assert "Подключение не создано" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_add_device_blocked_when_slot_empty(self, session: AsyncSession, sample_user: User):
        """Previous slot not occupied → 400 error."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("api.routers.user.get_user_devices", new_callable=AsyncMock, return_value=_mock_devices_response(1)),
            TestClient(app) as client,
        ):
            resp = client.post("/api/user/add-device")

        assert resp.status_code == 400
        assert "Подключите предыдущее устройство" in resp.json()["detail"]


class TestRemoveDevice:
    """POST /api/user/remove-device."""

    @pytest.mark.asyncio
    async def test_remove_device_creates_pending(self, session: AsyncSession, sample_user: User):
        """Schedules device for removal."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("api.routers.user.get_user_devices", new_callable=AsyncMock, return_value=_mock_devices_response(2)),
            TestClient(app) as client,
        ):
            resp = client.post("/api/user/remove-device", json={"hwid": "device0"})

        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    @pytest.mark.asyncio
    async def test_remove_last_device_fails(self, session: AsyncSession, sample_user: User):
        """Only 1 device limit → cannot remove."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(1)),
            TestClient(app) as client,
        ):
            resp = client.post("/api/user/remove-device", json={"hwid": "device0"})

        assert resp.status_code == 400
        assert "Минимум 1 устройство" in resp.json()["detail"]


class TestVpnStatus:
    """GET /api/user/vpn-status."""

    @pytest.mark.asyncio
    async def test_vpn_status_success(self, session: AsyncSession, sample_user: User):
        """Returns VPN status from Remnawave."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("api.routers.user.get_user_devices", new_callable=AsyncMock, return_value=_mock_devices_response(2)),
            TestClient(app) as client,
        ):
            resp = client.get("/api/user/vpn-status")

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ACTIVE"
        assert data["used_traffic_bytes"] == 1024 * 1024 * 500
        assert data["device_limit"] == 2

    @pytest.mark.asyncio
    async def test_vpn_status_no_uuid(self, session: AsyncSession, sample_user: User):
        """No Remnawave UUID → 400."""
        sample_user.remnawave_uuid = None
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.get("/api/user/vpn-status")

        assert resp.status_code == 400


class TestCreatePayment:
    """POST /api/payments/create."""

    # @pytest.mark.asyncio
    # async def test_stars_returns_invoice_id(self, session: AsyncSession, sample_user: User):
    #     """provider='stars', amount=100 → returns invoice_id (stars count)."""
    #     app = _create_test_app(override_user=sample_user, override_session=session)

    #     with patch("api.routers.payments.rub_to_stars", return_value=67), TestClient(app) as client:
    #         resp = client.post("/api/payments/create", json={"amount": 100, "provider": "stars"})

    #     assert resp.status_code == 200
    #     data = resp.json()
    #     assert data["invoice_id"] == "67"
    #     assert data["payment_url"] is None

    @pytest.mark.asyncio
    async def test_amount_too_small_rejected(self, session: AsyncSession, sample_user: User):
        """amount < 10 → validation error."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/payments/create", json={"amount": 5, "provider": "stars"})

        assert resp.status_code == 422  # Pydantic validation error
