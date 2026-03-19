from __future__ import annotations

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    bot_token: str
    admin_ids: list[int] = []

    # Database
    database_url: str

    # Remnawave
    remnawave_api_url: str = "http://remnawave:3000"
    remnawave_api_token: str = ""
    remnawave_sub_domain: str = "sub.mewmewvpn.online"
    default_squad_uuid: str = ""

    # Payments
    stars_to_rub_rate: float = 1.0
    yookassa_shop_id: str = ""
    yookassa_secret_key: str = ""
    heleket_api_key: str = ""
    heleket_merchant_id: str = ""
    heleket_webhook_url: str = ""

    # Billing
    device_price_per_day: int = 5
    billing_hour: int = 0
    billing_minute: int = 0
    billing_paused: bool = False

    # Referral
    referral_reward: int = 50

    # Frontend
    webapp_url: str = ""

    # Log bot
    log_bot_token: str = ""
    log_chat_id: int = 0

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
