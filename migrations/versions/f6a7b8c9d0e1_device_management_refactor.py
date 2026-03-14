"""Remove ip_limit and pending_ip_removal from users, add pending_device_removals table.

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-03-14

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f6a7b8c9d0e1"
down_revision: str | None = "e5f6a7b8c9d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Create pending_device_removals table
    op.create_table(
        "pending_device_removals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("hwid", sa.String(length=255), nullable=False),
        sa.Column("device_model", sa.String(length=255), nullable=True),
        sa.Column("platform", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_pending_device_removals_user_id", "pending_device_removals", ["user_id"])

    # Remove ip_limit and pending_ip_removal from users
    op.drop_column("users", "ip_limit")
    op.drop_column("users", "pending_ip_removal")


def downgrade() -> None:
    # Re-add ip_limit and pending_ip_removal to users
    op.add_column("users", sa.Column("ip_limit", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("users", sa.Column("pending_ip_removal", sa.Integer(), nullable=False, server_default="0"))

    # Drop pending_device_removals table
    op.drop_index("idx_pending_device_removals_user_id", table_name="pending_device_removals")
    op.drop_table("pending_device_removals")
