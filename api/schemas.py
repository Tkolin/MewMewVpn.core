"""Pydantic schemas for API request/response models."""

from __future__ import annotations

from pydantic import BaseModel, Field

# ── User ──


class UserResponse(BaseModel):
    balance: float
    status: str  # "active" | "inactive"
    device_limit: int
    device_count: int
    pending_removals_count: int
    daily_cost: float
    days_left: int
    referrals_count: int


class UserConnectionResponse(BaseModel):
    subscription_url: str


class DeviceResponse(BaseModel):
    hwid: str
    platform: str
    os_version: str = ""
    device_model: str = ""
    user_agent: str = ""
    created_at: str = ""
    updated_at: str = ""
    pending_removal: bool = False


class DevicesListResponse(BaseModel):
    devices: list[DeviceResponse]
    device_limit: int


class VpnStatusResponse(BaseModel):
    status: str
    used_traffic_bytes: int
    online_at: str | None = None
    device_limit: int
    devices: list[DeviceResponse] = []


# ── Payments ──


class CreatePaymentRequest(BaseModel):
    amount: int = Field(ge=10, le=100000)
    provider: str  # "stars" | "yoomoney" | "heleket"


class CreatePaymentResponse(BaseModel):
    payment_url: str | None = None
    invoice_id: str | None = None
    invoice_url: str | None = None
    model_config = {"from_attributes": True}


# ── Referral ──


class ReferralStatsResponse(BaseModel):
    total_earned: float
    referrals_count: int
    reward: float
    referral_link: str


# ── Device Management ──


class RemoveDeviceRequest(BaseModel):
    hwid: str
