"""link notifications to the entity they describe

Revision ID: e9a1b2c3d4f5
Revises: d3f9a1b2c4e5
Create Date: 2026-12-27 01:45:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e9a1b2c3d4f5"
down_revision: Union[str, None] = "d3f9a1b2c4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("entity_kind", sa.String(30), nullable=True))
    op.add_column("notifications", sa.Column("entity_id", sa.String(80), nullable=True))


def downgrade() -> None:
    op.drop_column("notifications", "entity_id")
    op.drop_column("notifications", "entity_kind")
