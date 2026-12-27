"""Keep server-owned evidence context out of editable case state."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "b8100de00002"
down_revision = "af6100de0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("cases", sa.Column("item_context", JSONB(), nullable=True))


def downgrade():
    op.drop_column("cases", "item_context")
