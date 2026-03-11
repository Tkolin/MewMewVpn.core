"""Remove devices and locations tables, move VPN fields to users

Revision ID: a1b2c3d4e5f6
Revises: c9994a9bf21f
Create Date: 2026-03-12 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "c9994a9bf21f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Add VPN columns to users table
    op.add_column("users", sa.Column("marzban_username", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("subscription_url", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("vless_link", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("ip_limit", sa.Integer(), nullable=False, server_default="0"))

    # 2. Migrate data from devices to users.
    # For each user, pick the first device (by id) that has ip_limit > 0,
    # and copy its marzban_username, subscription_url, vless_link.
    # Sum all ip_limits across devices for the user's total ip_limit.
    # The marzban_username format changes from "u{user_id}_{location_id}" to "u{user_id}"
    # but we keep the existing Marzban username to avoid breaking existing Marzban accounts.
    op.execute(
        """
        UPDATE users u SET
            marzban_username = d.marzban_username,
            subscription_url = d.subscription_url,
            vless_link = d.vless_link,
            ip_limit = d_sum.total_ip
        FROM (
            SELECT DISTINCT ON (user_id)
                user_id, marzban_username, subscription_url, vless_link
            FROM devices
            WHERE ip_limit > 0
            ORDER BY user_id, id
        ) d
        JOIN (
            SELECT user_id, COALESCE(SUM(ip_limit), 0) as total_ip
            FROM devices
            WHERE ip_limit > 0
            GROUP BY user_id
        ) d_sum ON d_sum.user_id = d.user_id
        WHERE u.id = d.user_id
        """
    )

    # 3. Remove server_default after migration (keep column default in ORM only)
    op.alter_column("users", "ip_limit", server_default=None)

    # 4. Drop devices table (cascade will handle FK constraints)
    op.drop_table("devices")

    # 5. Drop locations table
    op.drop_table("locations")


def downgrade() -> None:
    # Recreate locations table
    op.create_table(
        "locations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("flag", sa.String(10), nullable=False),
        sa.Column("marzban_url", sa.String(500), nullable=False),
        sa.Column("marzban_username", sa.String(255), nullable=False),
        sa.Column("marzban_password", sa.String(255), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Recreate devices table
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("marzban_username", sa.String(255), nullable=False),
        sa.Column("subscription_url", sa.Text(), nullable=True),
        sa.Column("vless_link", sa.Text(), nullable=True),
        sa.Column("ip_limit", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "location_id"),
    )
    op.create_index("idx_devices_user_id", "devices", ["user_id"])

    # Drop VPN columns from users
    op.drop_column("users", "ip_limit")
    op.drop_column("users", "vless_link")
    op.drop_column("users", "subscription_url")
    op.drop_column("users", "marzban_username")
