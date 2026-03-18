"""§1.3 Stars conversion + §1.4 YooKassa verification + §1.5 Heleket verification."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest


class TestStarsConversion:
    """§1.3 — stars_to_rub / rub_to_stars."""

    def test_stars_to_rub_correct(self):
        """100 stars at rate 1.5 → 150₽."""
        with patch("shared.services.payment_stars.settings") as mock_settings:
            mock_settings.stars_to_rub_rate = 1.5

            from shared.services.payment_stars import stars_to_rub

            result = stars_to_rub(100)
            assert result == Decimal("150.0")


class TestYooKassaVerification:
    """§1.4 — verify_yookassa_notification."""

    def test_valid_succeeded_event(self):
        """payment.succeeded event with status=succeeded → True."""
        from shared.services.payment_yookassa import verify_yookassa_notification

        data = {
            "event": "payment.succeeded",
            "object": {
                "id": "2a5b6c7d-0001-0002-0003-000000000001",
                "status": "succeeded",
                "amount": {"value": "100.00", "currency": "RUB"},
            },
        }
        assert verify_yookassa_notification(data) is True

    def test_wrong_event_type(self):
        """payment.waiting_for_capture event → False."""
        from shared.services.payment_yookassa import verify_yookassa_notification

        data = {
            "event": "payment.waiting_for_capture",
            "object": {"id": "test", "status": "waiting_for_capture"},
        }
        assert verify_yookassa_notification(data) is False

    def test_wrong_status(self):
        """payment.succeeded event but status != succeeded → False."""
        from shared.services.payment_yookassa import verify_yookassa_notification

        data = {
            "event": "payment.succeeded",
            "object": {"id": "test", "status": "canceled"},
        }
        assert verify_yookassa_notification(data) is False

    def test_empty_data(self):
        """Empty dict → False."""
        from shared.services.payment_yookassa import verify_yookassa_notification

        assert verify_yookassa_notification({}) is False


class TestYooKassaCreatePayment:
    """§1.4 — create_yookassa_payment."""

    @pytest.mark.asyncio
    async def test_create_payment_success(self):
        """Successful API call returns (payment_id, confirmation_url)."""
        from unittest.mock import MagicMock

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "2a5b6c7d-0001-0002-0003-000000000001",
            "status": "pending",
            "confirmation": {
                "type": "redirect",
                "confirmation_url": "https://yoomoney.ru/checkout/payments/v2/contract?orderId=test",
            },
        }
        mock_response.raise_for_status = MagicMock()

        with patch("shared.services.payment_yookassa.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            from shared.services.payment_yookassa import create_yookassa_payment

            payment_id, url = await create_yookassa_payment(100)
            assert payment_id == "2a5b6c7d-0001-0002-0003-000000000001"
            assert "yoomoney.ru" in url

    @pytest.mark.asyncio
    async def test_create_payment_failure(self):
        """API error returns (None, None)."""
        with patch("shared.services.payment_yookassa.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post.side_effect = Exception("Connection error")
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            from shared.services.payment_yookassa import create_yookassa_payment

            payment_id, url = await create_yookassa_payment(100)
            assert payment_id is None
            assert url is None


class TestHeleketVerification:
    """§1.5 — verify_heleket_callback."""

    def test_paid_status_returns_true(self):
        """Callback with status='paid' → True."""
        from shared.services.payment_heleket import verify_heleket_callback

        assert verify_heleket_callback({"status": "paid"}) is True

    def test_expired_status_returns_false(self):
        """Callback with status='expired' → False."""
        from shared.services.payment_heleket import verify_heleket_callback

        assert verify_heleket_callback({"status": "expired"}) is False
