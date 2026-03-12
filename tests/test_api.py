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
        """Sufficient balance → ip_limit increases, Marzban called."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with patch("api.routers.user.get_default_client") as mock_marzban:
            mock_client = AsyncMock()
            mock_marzban.return_value = mock_client

            with TestClient(app) as client:
                resp = client.post("/api/user/add-ip")

            assert resp.status_code == 200
            assert resp.json()["ip_limit"] == 3
            mock_client.set_ip_limit.assert_called_once_with("u1", 3)


class TestRemoveIp:
    """§2.4 — POST /api/user/remove-ip."""

    @pytest.mark.asyncio
    async def test_remove_ip_success(self, session: AsyncSession, sample_user: User):
        """ip_limit=2 → ip_limit=1 after remove."""
        app = _create_test_app(override_user=sample_user, override_session=session)

        with patch("api.routers.user.get_default_client") as mock_marzban:
            mock_client = AsyncMock()
            mock_marzban.return_value = mock_client

            with TestClient(app) as client:
                resp = client.post("/api/user/remove-ip")

            assert resp.status_code == 200
            assert resp.json()["ip_limit"] == 1
            mock_client.set_ip_limit.assert_called_once_with("u1", 1)

    @pytest.mark.asyncio
    async def test_remove_last_ip_fails(self, session: AsyncSession, sample_user: User):
        """ip_limit=1 → error, cannot remove last IP."""
        sample_user.ip_limit = 1
        await session.flush()

        app = _create_test_app(override_user=sample_user, override_session=session)

        with TestClient(app) as client:
            resp = client.post("/api/user/remove-ip")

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
