"""hide ancestors removed by moderation

Revision ID: e2b9c4f7a610
Revises: d7a3f2c81e45
Create Date: 2026-11-29 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e2b9c4f7a610"
down_revision: str | Sequence[str] | None = "d7a3f2c81e45"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "template_ancestors",
        sa.Column("removed_by_moderation", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.execute(
        """
        UPDATE template_ancestors
        SET removed_by_moderation = true
        FROM templates
        WHERE template_ancestors.ancestor_id = templates.id
          AND (templates.moderation = 'hidden' OR templates.deletion_reason IS NOT NULL)
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("template_ancestors", "removed_by_moderation")
