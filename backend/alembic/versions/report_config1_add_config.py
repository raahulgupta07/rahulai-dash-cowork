"""add config JSON column to reports (Phase 3 approval-gate broadening)

Revision ID: report_config1
Revises: cowork_approval1
Create Date: 2026-07-13

Generic per-report JSON bag. Nullable, no server_default -> existing rows get
NULL (app code treats NULL as {} everywhere it's read). Used for
`approval_mode_set_by_user` (marker distinguishing an explicit dial pick from
the legacy `approval_mode='manual'` column default) and `approval_allow_tools`
(the "always allow this tool" per-run allow-list). Purely additive; nothing
reads this column unless HYBRID_COWORK is on.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'report_config1'
down_revision: Union[str, None] = 'cowork_approval1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('reports', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('config', sa.JSON(), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table('reports', schema=None) as batch_op:
        batch_op.drop_column('config')
