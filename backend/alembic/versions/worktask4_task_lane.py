"""work_tasks.lane (Phase 6 — OpenHands worker lane)

Revision ID: worktask4
Revises: worktask3
Create Date: 2026-07-13

Adds the nullable execution-lane column: 'native' (the existing AgentV2/BI
engine — default, unchanged) or 'openhands' (the egress-locked OpenHands sidecar
for deep code/shell steps, gated by HYBRID_OPENHANDS_LANE). Additive + idempotent.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'worktask4'
down_revision: Union[str, None] = 'worktask3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_tasks"):
        cols = {c["name"] for c in inspector.get_columns("work_tasks")}
        if "lane" not in cols:
            op.add_column("work_tasks", sa.Column("lane", sa.String(), nullable=True, server_default="native"))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_tasks"):
        cols = {c["name"] for c in inspector.get_columns("work_tasks")}
        if "lane" in cols:
            op.drop_column("work_tasks", "lane")
