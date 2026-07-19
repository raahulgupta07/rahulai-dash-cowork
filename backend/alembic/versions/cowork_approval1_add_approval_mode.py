"""add approval_mode to reports (cowork approval gate)

Revision ID: cowork_approval1
Revises: metricsview1
Create Date: 2026-07-12

Adds the cowork approval gate column. Inert unless a report's mode == 'cowork'
and the HYBRID_COWORK flag is on. server_default='manual' → existing rows and
all non-cowork reports are unaffected (safest value).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cowork_approval1'
down_revision: Union[str, None] = 'metricsview1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('reports', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'approval_mode',
                sa.String(),
                nullable=False,
                server_default='manual',
            )
        )


def downgrade() -> None:
    with op.batch_alter_table('reports', schema=None) as batch_op:
        batch_op.drop_column('approval_mode')
