"""§2.1 — Telegram MiniApp initData authentication tests."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from unittest.mock import patch
from urllib.parse import urlencode


class TestValidateInitData:
    """§2.1 — validate_init_data."""

    def _build_init_data(self, bot_token: str, user_data: dict, auth_date: int | None = None) -> str:
        """Helper: build a valid initData string with correct HMAC-SHA256 signature."""
        if auth_date is None:
            auth_date = int(time.time())

        user_json = json.dumps(user_data, separators=(",", ":"))

        params = {
            "user": user_json,
            "auth_date": str(auth_date),
        }

        # Build data-check-string (sorted, excluding hash)
        data_pairs = sorted(f"{k}={v}" for k, v in params.items())
        data_check_string = "\n".join(data_pairs)

        # Compute HMAC
        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        params["hash"] = computed_hash
        return urlencode(params)

    def test_valid_init_data_passes(self):
        """Valid initData with correct HMAC-SHA256 → returns user dict."""
        bot_token = "123:FAKE_TEST_TOKEN"
        user_data = {"id": 12345, "first_name": "Test", "username": "testuser"}

        init_data = self._build_init_data(bot_token, user_data)

        with patch("api.auth.settings") as mock_settings:
            mock_settings.bot_token = bot_token

            from api.auth import validate_init_data

            result = validate_init_data(init_data)
            assert result is not None
            assert result["id"] == 12345
            assert result["first_name"] == "Test"

    def test_expired_init_data_rejected(self):
        """initData with auth_date older than 1 hour → None."""
        bot_token = "123:FAKE_TEST_TOKEN"
        user_data = {"id": 12345, "first_name": "Test"}
        old_auth_date = int(time.time()) - 7200  # 2 hours ago

        init_data = self._build_init_data(bot_token, user_data, auth_date=old_auth_date)

        with patch("api.auth.settings") as mock_settings:
            mock_settings.bot_token = bot_token

            from api.auth import validate_init_data

            result = validate_init_data(init_data)
            assert result is None

    def test_tampered_init_data_rejected(self):
        """Modified field after signing → None."""
        bot_token = "123:FAKE_TEST_TOKEN"
        user_data = {"id": 12345, "first_name": "Test"}

        init_data = self._build_init_data(bot_token, user_data)
        # Tamper with it
        init_data = init_data.replace("12345", "99999")

        with patch("api.auth.settings") as mock_settings:
            mock_settings.bot_token = bot_token

            from api.auth import validate_init_data

            result = validate_init_data(init_data)
            assert result is None
