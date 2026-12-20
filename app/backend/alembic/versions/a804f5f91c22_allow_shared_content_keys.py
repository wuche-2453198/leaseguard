"""allow shared content keys

Revision ID: a804f5f91c22
Revises: 7c2f0a93e615
Create Date: 2026-12-20 17:00:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "a804f5f91c22"
down_revision: Union[str, None] = "7c2f0a93e615"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("stored_files_storage_key_key", "stored_files", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint(
        "stored_files_storage_key_key",
        "stored_files",
        ["storage_key"],
    )
