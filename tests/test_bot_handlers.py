"""§3.1-3.4 — Bot handler tests."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user import User


def _make_mock_message(telegram_id: int = 111111, text: str = "/start", username: str = "testuser"):
    """Create a mock aiogram Message object."""
    msg = AsyncMock()
    msg.from_user = MagicMock()
    msg.from_user.id = telegram_id
    msg.from_user.username = username
    msg.from_user.first_name = "Test"
    msg.text = text
    msg.answer = AsyncMock()
    msg.answer_photo = AsyncMock()
    msg.bot = AsyncMock()
    return msg


def _make_mock_callback(telegram_id: int = 111111):
    """Create a mock aiogram CallbackQuery object."""
    cb = AsyncMock()
    cb.from_user = MagicMock()
    cb.from_user.id = telegram_id
    cb.answer = AsyncMock()
    cb.message = AsyncMock()
    cb.message.edit_text = AsyncMock()
    cb.message.answer = AsyncMock()
    cb.bot = AsyncMock()
    return cb


class TestStartHandler:
    """§3.1 — /start registration."""

    @pytest.mark.asyncio
    async def test_new_user_created_with_balance_50(self, session: AsyncSession):
        """New user /start → User created with balance=50₽, Marzban create_user called."""
        msg = _make_mock_message(telegram_id=999999, text="/start")

        with (
            patch("bot.handlers.start.get_default_client") as mock_marzban,
            patch("bot.handlers.start.generate_qr_bytes", return_value=b"fake_qr"),
        ):
            mock_client = AsyncMock()
            mock_client.create_user = AsyncMock(
                return_value={
                    "links": ["vless://test_link"],
                    "subscription_url": "/sub/test_user",
                }
            )
            mock_marzban.return_value = mock_client

            from bot.handlers.start import cmd_start

            await cmd_start(msg, session)

        # Verify user created in DB
        result = await session.execute(select(User).where(User.telegram_id == 999999))
        user = result.scalar_one_or_none()
        assert user is not None
        assert user.balance == Decimal("50")
        assert user.ip_limit == 1
        assert user.marzban_username is not None

        # Marzban was called
        mock_client.create_user.assert_called_once()


class TestConnectionHandler:
    """§3.2 — IP management."""

    @pytest.mark.asyncio
    async def test_add_ip_insufficient_balance(self, session: AsyncSession):
        """User with balance < price clicking add_ip → error message."""
        user = User(
            telegram_id=222222,
            username="pooruser",
            first_name="Poor",
            balance=Decimal("3"),
            ip_limit=1,
            marzban_username="u2",
        )
        session.add(user)
        await session.flush()

        cb = _make_mock_callback(telegram_id=222222)

        from bot.handlers.connection import add_ip

        await add_ip(cb, session)

        # Should show insufficient funds message
        cb.message.edit_text.assert_called_once()
        call_text = cb.message.edit_text.call_args[0][0]
        assert "Недостаточно" in call_text


class TestPaymentsHandler:
    """§3.3 — Stars pre_checkout."""

    @pytest.mark.asyncio
    async def test_pre_checkout_answers_ok(self):
        """pre_checkout_query → answer(ok=True)."""
        pre_checkout = AsyncMock()

        from bot.handlers.payments import process_pre_checkout

        await process_pre_checkout(pre_checkout)

        pre_checkout.answer.assert_called_once_with(ok=True)


class TestAdminHandler:
    """§3.4 — Admin access control."""

    def test_non_admin_denied(self):
        """User not in admin_ids → is_admin returns False."""
        with patch("bot.handlers.admin.settings") as mock_settings:
            mock_settings.admin_ids = [100, 200]

            from bot.handlers.admin import is_admin

            assert is_admin(100) is True
            assert is_admin(999) is False
