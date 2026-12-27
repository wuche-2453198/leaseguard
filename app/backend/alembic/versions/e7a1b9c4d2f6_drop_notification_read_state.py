"""drop notification read state

Revision ID: e7a1b9c4d2f6
Revises: c4e8f2a1b7d9
Create Date: 2026-12-21 00:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e7a1b9c4d2f6"
down_revision: Union[str, None] = "c4e8f2a1b7d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("notifications", "read_at")


def downgrade() -> None:
    op.add_column(
        "notifications",
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
    )
