"""Migrate Marzban fields to Remnawave fields on users table.

Revision ID: b3f7a8d9e0c1
Revises: a1b2c3d4e5f6
Create Date: 2026-03-12

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b3f7a8d9e0c1"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Rename marzban_username → remnawave_username
    op.alter_column("users", "marzban_username", new_column_name="remnawave_username")

    # Add new Remnawave-specific columns
    op.add_column("users", sa.Column("remnawave_uuid", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("short_uuid", sa.String(255), nullable=True))

    # Drop old Marzban-specific columns
    op.drop_column("users", "subscription_url")
    op.drop_column("users", "vless_link")


def downgrade() -> None:
    # Re-add old Marzban columns
    op.add_column("users", sa.Column("vless_link", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("subscription_url", sa.Text(), nullable=True))

    # Drop Remnawave-specific columns
    op.drop_column("users", "short_uuid")
    op.drop_column("users", "remnawave_uuid")

    # Rename back
    op.alter_column("users", "remnawave_username", new_column_name="marzban_username")
