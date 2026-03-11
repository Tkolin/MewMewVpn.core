"""Telegram MiniApp initData HMAC-SHA256 validation."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from urllib.parse import parse_qs, unquote

from shared.config import settings

logger = logging.getLogger(__name__)

# initData is valid for 1 hour
INIT_DATA_EXPIRY_SECONDS = 3600


def validate_init_data(init_data: str) -> dict | None:
    """Validate Telegram MiniApp initData string.

    Returns parsed user dict on success, None on failure.
    See: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not init_data:
        return None

    try:
        parsed = parse_qs(init_data, keep_blank_values=True)
        received_hash = parsed.get("hash", [None])[0]
        if not received_hash:
            return None

        # Build data-check-string: sorted key=value pairs excluding hash
        data_pairs = []
        for key, values in parsed.items():
            if key == "hash":
                continue
            data_pairs.append(f"{key}={values[0]}")
        data_pairs.sort()
        data_check_string = "\n".join(data_pairs)

        # HMAC: secret_key = HMAC-SHA256("WebAppData", bot_token)
        secret_key = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(computed_hash, received_hash):
            return None

        # Check auth_date expiry
        auth_date_str = parsed.get("auth_date", [None])[0]
        if auth_date_str:
            auth_date = int(auth_date_str)
            if time.time() - auth_date > INIT_DATA_EXPIRY_SECONDS:
                return None

        # Parse user JSON
        user_str = parsed.get("user", [None])[0]
        if not user_str:
            return None

        return json.loads(unquote(user_str))

    except Exception:
        logger.exception("Failed to validate initData")
        return None
