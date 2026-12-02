"""index templates by owner and creation

Revision ID: f4c8d1a93b27
Revises: e2b9c4f7a610
Create Date: 2026-11-29 11:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f4c8d1a93b27"
down_revision: str | Sequence[str] | None = "e2b9c4f7a610"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        "ix_templates_owner_id_created_at",
        "templates",
        ["owner_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_templates_owner_id_created_at", table_name="templates")
