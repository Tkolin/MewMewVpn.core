from __future__ import annotations

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Telegram
    bot_token: str
    admin_ids: list[int] = []

    # Database
    database_url: str

    # Marzban defaults
    marzban_default_url: str = "http://77.110.103.87:18443"
    marzban_default_username: str = "admin"
    marzban_default_password: str = "fIhKZLRuMfQa"

    # Payments
    stars_to_rub_rate: float = 1.5
    yoomoney_wallet: str = ""
    yoomoney_secret: str = ""
    heleket_api_key: str = ""
    heleket_merchant_id: str = ""
    heleket_webhook_url: str = ""

    # Billing
    device_price_per_day: int = 5
    billing_hour: int = 0
    billing_minute: int = 0
    billing_paused: bool = False

    # Referral
    referral_percent: int = 10

    # Notifications
    low_balance_threshold: int = 20

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v: str | int | list[int]) -> list[int]:
        if isinstance(v, int):
            return [v]
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v


settings = Settings()  # type: ignore[call-arg]
