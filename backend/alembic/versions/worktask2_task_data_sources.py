"""work_tasks.data_source_ids (Phase 4 — data-bound tasks)

Revision ID: worktask2
Revises: worktask1
Create Date: 2026-07-13

Adds the nullable JSON column that lets a Work task target specific data
sources (baked into its report at run time). Additive + idempotent.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'worktask2'
down_revision: Union[str, None] = 'worktask1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_tasks"):
        cols = {c["name"] for c in inspector.get_columns("work_tasks")}
        if "data_source_ids" not in cols:
            op.add_column("work_tasks", sa.Column("data_source_ids", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_tasks"):
        cols = {c["name"] for c in inspector.get_columns("work_tasks")}
        if "data_source_ids" in cols:
            op.drop_column("work_tasks", "data_source_ids")
