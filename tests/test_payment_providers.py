"""§1.3 Stars conversion + §1.4 YooMoney verification + §1.5 Heleket verification."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from unittest.mock import patch


class TestStarsConversion:
    """§1.3 — stars_to_rub / rub_to_stars."""

    def test_stars_to_rub_correct(self):
        """100 stars at rate 1.5 → 150₽."""
        with patch("shared.services.payment_stars.settings") as mock_settings:
            mock_settings.stars_to_rub_rate = 1.5

            from shared.services.payment_stars import stars_to_rub

            result = stars_to_rub(100)
            assert result == Decimal("150.0")


class TestYooMoneyVerification:
    """§1.4 — verify_yoomoney_notification."""

    def test_valid_hmac_signature(self):
        """Construct a valid SHA1 payload and verify → True."""
        secret = "test_secret_key"

        data = {
            "notification_type": "p2p-incoming",
            "operation_id": "123456",
            "amount": "100.00",
            "currency": "643",
            "datetime": "2024-01-01T00:00:00.000+03:00",
            "sender": "41001234567890",
            "codepro": "false",
            "label": "vpn_1_100_abcd1234",
        }

        # Build the expected hash
        check_fields = [
            data["notification_type"],
            data["operation_id"],
            data["amount"],
            data["currency"],
            data["datetime"],
            data["sender"],
            data["codepro"],
            secret,
            data["label"],
        ]
        check_string = "&".join(check_fields)
        expected_hash = hashlib.sha1(check_string.encode()).hexdigest()
        data["sha1_hash"] = expected_hash

        with patch("shared.services.payment_yoomoney.settings") as mock_settings:
            mock_settings.yoomoney_secret = secret

            from shared.services.payment_yoomoney import verify_yoomoney_notification

            assert verify_yoomoney_notification(data) is True

    def test_label_roundtrip(self):
        """generate_payment_label → parse_yoomoney_label roundtrip."""
        from shared.services.payment_yoomoney import generate_payment_label, parse_yoomoney_label

        label = generate_payment_label(42, 100)
        parsed = parse_yoomoney_label(label)
        assert parsed == (42, 100)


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
