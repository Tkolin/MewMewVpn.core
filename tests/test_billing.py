"""Billing + Payment processing tests."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.billing_log import BillingLog
from shared.models.payment import Payment
from shared.models.referral import ReferralReward
from shared.models.user import User


def _mock_rw_user(hwid_device_limit: int = 2):
    rw = AsyncMock()
    rw.hwid_device_limit = hwid_device_limit
    rw.status = "ACTIVE"
    return rw


class TestDailyBilling:
    """run_daily_billing."""

    @pytest.mark.asyncio
    async def test_charge_sufficient_balance(self, session: AsyncSession, sample_user: User, mock_bot):
        """User with balance=100, device_limit=2, price=5 → balance=90, BillingLog(status=charged, amount=10)."""
        with (
            patch("shared.services.billing.settings") as mock_settings,
            patch("shared.services.billing.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(2)),
            patch("shared.services.billing.update_user_expire", new_callable=AsyncMock),
            patch("shared.services.billing.process_pending_removals", new_callable=AsyncMock),
            patch("shared.services.billing.notify_subscription_expiring", new_callable=AsyncMock),
            patch("shared.services.billing.notify_low_balance", new_callable=AsyncMock),
            patch("shared.services.billing.notify_last_day", new_callable=AsyncMock),
            patch("shared.services.billing.notify_vpn_disabled", new_callable=AsyncMock),
            patch("shared.services.billing.log_billing_summary", new_callable=AsyncMock),
        ):
            mock_settings.billing_paused = False
            mock_settings.device_price_per_day = 5

            from shared.services.billing import run_daily_billing

            result = await run_daily_billing(session, mock_bot)

            assert result.charged == 1
            assert result.insufficient == 0
            assert result.errors == 0
            assert result.total_amount == Decimal("10")

            # Refresh user from DB
            await session.refresh(sample_user)
            assert sample_user.balance == Decimal("90")

            # Check BillingLog
            logs = (await session.execute(select(BillingLog))).scalars().all()
            assert len(logs) == 1
            assert logs[0].status == "charged"
            assert logs[0].amount == Decimal("10")
            assert logs[0].balance_before == Decimal("100")
            assert logs[0].balance_after == Decimal("90")


class TestPaymentProcessing:
    """process_successful_payment."""

    @pytest.mark.asyncio
    async def test_credit_balance(self, session: AsyncSession, sample_user: User, mock_bot):
        """User with balance=10, payment 100₽ → balance=110."""
        sample_user.balance = Decimal("10")
        sample_user.referrer_id = None
        await session.flush()

        # Create a payment record
        payment = Payment(
            user_id=sample_user.id,
            amount=Decimal("100"),
            provider="yookassa",
            status="completed",
        )
        session.add(payment)
        await session.flush()

        with (
            patch("shared.services.billing.enable_user", new_callable=AsyncMock),
            patch("shared.services.billing.get_user_by_uuid", new_callable=AsyncMock, return_value=_mock_rw_user(1)),
            patch("shared.services.billing.update_user_expire", new_callable=AsyncMock),
            patch("shared.services.billing.notify_vpn_restored", new_callable=AsyncMock),
            patch("shared.services.billing.log_payment", new_callable=AsyncMock),
        ):
            from shared.services.billing import process_successful_payment

            await process_successful_payment(session, mock_bot, sample_user.id, Decimal("100"), payment.id)

            await session.refresh(sample_user)
            assert sample_user.balance == Decimal("110")

            # No referral rewards (no referrer)
            rewards = (await session.execute(select(ReferralReward))).scalars().all()
            assert len(rewards) == 0
