"""Referral: fixed reward on registration instead of percent on payment.

Revision ID: g7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-03-14

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "g7b8c9d0e1f2"
down_revision: str = "f6a7b8c9d0e1"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Rename users.referral_percent -> referral_reward and change default
    op.alter_column(
        "users",
        "referral_percent",
        new_column_name="referral_reward",
        type_=sa.Numeric(10, 2),
        server_default="50",
    )
    # Set existing users' referral_reward to 50 (they had percent before)
    op.execute("UPDATE users SET referral_reward = 50")

    # Drop percent_applied and payment_id from referral_rewards
    op.drop_column("referral_rewards", "percent_applied")
    op.drop_column("referral_rewards", "payment_id")


def downgrade() -> None:
    # Re-add payment_id and percent_applied
    op.add_column(
        "referral_rewards",
        sa.Column("payment_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(None, "referral_rewards", "payments", ["payment_id"], ["id"], ondelete="CASCADE")
    op.add_column(
        "referral_rewards",
        sa.Column("percent_applied", sa.Numeric(5, 2), nullable=False, server_default="10"),
    )

    # Rename back
    op.alter_column(
        "users",
        "referral_reward",
        new_column_name="referral_percent",
        type_=sa.Numeric(5, 2),
        server_default="10",
    )
    op.execute("UPDATE users SET referral_percent = 10")
