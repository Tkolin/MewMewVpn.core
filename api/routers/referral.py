"""Referral endpoints: GET /referral/stats."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Request
from sqlalchemy import func, select

from api.deps import CurrentUser, SessionDep
from api.schemas import ReferralStatsResponse
from shared.models.referral import ReferralReward
from shared.models.user import User

router = APIRouter(prefix="/referral", tags=["referral"])


@router.get("/stats", response_model=ReferralStatsResponse)
async def get_stats(request: Request, user: CurrentUser, session: SessionDep) -> ReferralStatsResponse:
    # Referral count
    ref_count_stmt = select(func.count()).select_from(User).where(User.referrer_id == user.id)
    ref_count_result = await session.execute(ref_count_stmt)
    referrals_count = ref_count_result.scalar() or 0

    # Total earned
    ref_earned_stmt = select(func.coalesce(func.sum(ReferralReward.amount), Decimal("0"))).where(
        ReferralReward.referrer_id == user.id
    )
    ref_earned_result = await session.execute(ref_earned_stmt)
    total_earned = ref_earned_result.scalar() or Decimal("0")

    bot_username = request.app.state.bot_username
    referral_link = f"https://t.me/{bot_username}?start=ref_{user.telegram_id}"

    return ReferralStatsResponse(
        total_earned=float(total_earned),
        referrals_count=referrals_count,
        percent=float(user.referral_percent),
        referral_link=referral_link,
    )
