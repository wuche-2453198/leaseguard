"""Persist the current review's orchestration checkpoint, including its last receipt."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "af6100de0001"
down_revision = "c4e8f2a1b7d9"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contract_reviews", sa.Column("agent_state", JSONB(), nullable=True))


def downgrade():
    op.drop_column("contract_reviews", "agent_state")
