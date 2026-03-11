"""Pydantic schemas for API request/response models."""

from __future__ import annotations

from pydantic import BaseModel, Field

# ── User ──


class UserResponse(BaseModel):
    balance: float
    status: str  # "active" | "inactive"
    devices_count: int
    daily_cost: float
    days_left: int
    referrals_count: int


class LocationOut(BaseModel):
    id: int
    name: str
    flag: str


class UserConnectionResponse(BaseModel):
    vless_link: str
    subscription_url: str
    locations: list[LocationOut]


# ── Devices ──


class DeviceRequest(BaseModel):
    location_id: int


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
