"""§2.2-2.6 — API endpoint tests."""

from __future__ import annotations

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

    # Override dependencies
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


class TestGetMe:
    """§2.2 — GET /api/user/me."""

    @pytest.mark.asyncio
    async def test_returns_user_data(self, session: AsyncSession, sample_user: User):
        """Returns correct user fields: balance, status, ip_limit, daily_cost, days_left."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.get("/api/user/me")

        assert resp.status_code == 200
        data = resp.json()
        assert data["balance"] == 100.0
        assert data["status"] == "active"
        assert data["ip_limit"] == 2
        assert data["daily_cost"] == 10.0  # 2 * 5
        assert data["days_left"] == 10  # 100 / 10


class TestAddIp:
    """§2.3 — POST /api/user/add-ip."""

    @pytest.mark.asyncio
    async def test_add_ip_success(self, session: AsyncSession, sample_user: User):
        """Sufficient balance → ip_limit increases, balance charged, Remnawave called."""
        app = _create_test_app(override_user=sample_user, override_session=session)
        initial_balance = float(sample_user.balance)

        with patch("api.routers.user.update_device_limit", new_callable=AsyncMock) as mock_update:
            with TestClient(app) as client:
                resp = client.post("/api/user/add-ip")

            assert resp.status_code == 200
            assert resp.json()["ip_limit"] == 3
            mock_update.assert_called_once_with("550e8400-e29b-41d4-a716-446655440000", 3)
            # Balance should be charged device_price_per_day (5 RUB)
            assert float(sample_user.balance) == initial_balance - 5

    @pytest.mark.asyncio
    async def test_add_ip_insufficient_balance(self, session: AsyncSession, sample_user: User):
        """Balance < device_price_per_day → 400 error."""
        from decimal import Decimal

        sample_user.balance = Decimal("3")
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/add-ip")

        assert resp.status_code == 400
        assert "Недостаточно средств" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_add_ip_no_remnawave_uuid(self, session: AsyncSession, sample_user: User):
        """No Remnawave UUID → 400 error."""
        sample_user.remnawave_uuid = None
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/add-ip")

        assert resp.status_code == 400
        assert "Подключение не создано" in resp.json()["detail"]


class TestRemoveIp:
    """§2.4 — POST /api/user/remove-ip (marks for pending removal)."""

    @pytest.mark.asyncio
    async def test_remove_ip_marks_pending(self, session: AsyncSession, sample_user: User):
        """ip_limit=2 → pending_ip_removal increases by 1, ip_limit stays."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/remove-ip")

        assert resp.status_code == 200
        data = resp.json()
        assert data["ip_limit"] == 2  # ip_limit unchanged
        assert data["pending_ip_removal"] == 1

    @pytest.mark.asyncio
    async def test_remove_last_active_ip_fails(self, session: AsyncSession, sample_user: User):
        """Only 1 active slot left → error, cannot remove last IP."""
        sample_user.ip_limit = 1
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/remove-ip")

        assert resp.status_code == 400
        assert "Минимум 1 устройство" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_remove_ip_respects_pending(self, session: AsyncSession, sample_user: User):
        """ip_limit=2, pending=1 → active=1, cannot remove more."""
        sample_user.pending_ip_removal = 1
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/remove-ip")

        assert resp.status_code == 400


class TestCancelRemoveIp:
    """POST /api/user/cancel-remove-ip."""

    @pytest.mark.asyncio
    async def test_cancel_remove_success(self, session: AsyncSession, sample_user: User):
        """pending=1 → cancel → pending=0."""
        sample_user.pending_ip_removal = 1
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/cancel-remove-ip")

        assert resp.status_code == 200
        assert resp.json()["pending_ip_removal"] == 0

    @pytest.mark.asyncio
    async def test_cancel_remove_no_pending(self, session: AsyncSession, sample_user: User):
        """pending=0 → cancel → 400 error."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/cancel-remove-ip")

        assert resp.status_code == 400


class TestVpnStatus:
    """GET /api/user/vpn-status."""

    @pytest.mark.asyncio
    async def test_vpn_status_success(self, session: AsyncSession, sample_user: User):
        """Returns VPN status from Remnawave."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        mock_rw_user = AsyncMock()
        mock_rw_user.status = "ACTIVE"
        mock_rw_user.user_traffic = AsyncMock()
        mock_rw_user.user_traffic.used_traffic_bytes = 1024 * 1024 * 500  # 500 MB
        mock_rw_user.online_at = "2026-03-14T12:00:00Z"
        mock_rw_user.hwid_device_limit = 2

        with (
            patch("api.routers.user.get_user_by_uuid", new_callable=AsyncMock, return_value=mock_rw_user),
            TestClient(app) as client,
        ):
            resp = client.get("/api/user/vpn-status")

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ACTIVE"
        assert data["used_traffic_bytes"] == 1024 * 1024 * 500
        assert data["hwid_device_limit"] == 2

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
    """§2.5 — POST /api/payments/create."""

    @pytest.mark.asyncio
    async def test_stars_returns_invoice_id(self, session: AsyncSession, sample_user: User):
        """provider='stars', amount=100 → returns invoice_id (stars count)."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with patch("api.routers.payments.rub_to_stars", return_value=67), TestClient(app) as client:
            resp = client.post("/api/payments/create", json={"amount": 100, "provider": "stars"})

        assert resp.status_code == 200
        data = resp.json()
        assert data["invoice_id"] == "67"
        assert data["payment_url"] is None

    @pytest.mark.asyncio
    async def test_amount_too_small_rejected(self, session: AsyncSession, sample_user: User):
        """amount < 10 → validation error."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/payments/create", json={"amount": 5, "provider": "stars"})

        assert resp.status_code == 422  # Pydantic validation error
