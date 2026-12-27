"""usability fixes: notification read state and review error detail

Revision ID: d3f9a1b2c4e5
Revises: ca0925940001
Create Date: 2026-12-26 23:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d3f9a1b2c4e5"
down_revision: Union[str, None] = "ca0925940001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("notifications", sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("notifications", sa.Column("link_view", sa.String(30), nullable=True))
    op.add_column("contract_reviews", sa.Column("error", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("contract_reviews", "error")
    op.drop_column("notifications", "link_view")
    op.drop_column("notifications", "dismissed_at")
    op.drop_column("notifications", "read_at")
