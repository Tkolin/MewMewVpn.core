"""Pydantic schemas for API request/response models."""

from __future__ import annotations

from pydantic import BaseModel, Field

# ── User ──


class UserResponse(BaseModel):
    balance: float
    status: str  # "active" | "inactive"
    ip_limit: int
    pending_ip_removal: int
    daily_cost: float
    days_left: int
    referrals_count: int


class UserConnectionResponse(BaseModel):
    subscription_url: str


class VpnStatusResponse(BaseModel):
    status: str
    used_traffic_bytes: int
    online_at: str | None = None
    hwid_device_limit: int


# ── Payments ──


class CreatePaymentRequest(BaseModel):
    amount: int = Field(ge=10, le=100000)
    provider: str  # "stars" | "yoomoney" | "heleket"


class CreatePaymentResponse(BaseModel):
    payment_url: str | None = None
    invoice_id: str | None = None
    model_config = {"from_attributes": True}


# ── Referral ──


class ReferralStatsResponse(BaseModel):
    total_earned: float
    referrals_count: int
    percent: float
    referral_link: str
