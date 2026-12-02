"""add round move count to placements

Revision ID: c7a2e9d4f1b8
Revises: b8d3e5f1c2a4
Create Date: 2026-12-02 14:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7a2e9d4f1b8"
down_revision: str | Sequence[str] | None = "b8d3e5f1c2a4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("placements", sa.Column("round_move_count", sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("placements", "round_move_count")
