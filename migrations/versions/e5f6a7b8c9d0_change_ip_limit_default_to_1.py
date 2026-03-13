"""Change ip_limit default from 0 to 1.

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-03-13

"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e5f6a7b8c9d0"
down_revision: str | None = "d4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("users", "ip_limit", server_default="1")
    # Update existing users that have ip_limit=0 to 1
    op.execute("UPDATE users SET ip_limit = 1 WHERE ip_limit = 0")


def downgrade() -> None:
    op.alter_column("users", "ip_limit", server_default="0")
