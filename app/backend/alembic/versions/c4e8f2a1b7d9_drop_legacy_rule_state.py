"""drop legacy rule state

Revision ID: c4e8f2a1b7d9
Revises: a804f5f91c22
Create Date: 2026-12-20 17:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c4e8f2a1b7d9"
down_revision: Union[str, None] = "a804f5f91c22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_table("system_state")


def downgrade() -> None:
    op.create_table(
        "system_state",
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
