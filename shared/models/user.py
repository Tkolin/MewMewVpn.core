from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.models.base import Base

if TYPE_CHECKING:
    from shared.models.payment import Payment
    from shared.models.referral import ReferralReward


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(255))
    first_name: Mapped[str | None] = mapped_column(String(255))
    balance: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    referrer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    referral_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("10"))

    # VPN connection fields (Remnawave)
    remnawave_username: Mapped[str | None] = mapped_column(String(255))
    remnawave_uuid: Mapped[str | None] = mapped_column(String(255))
    short_uuid: Mapped[str | None] = mapped_column(String(255))
    ip_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pending_ip_removal: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    referrer: Mapped[User | None] = relationship("User", remote_side="User.id", lazy="selectin")
    payments: Mapped[list[Payment]] = relationship("Payment", back_populates="user", lazy="selectin")
    referral_rewards: Mapped[list[ReferralReward]] = relationship(
        "ReferralReward", foreign_keys="ReferralReward.referrer_id", back_populates="referrer", lazy="selectin"
    )

    __table_args__ = (
        Index("idx_users_telegram_id", "telegram_id"),
        Index("idx_users_referrer_id", "referrer_id"),
    )
