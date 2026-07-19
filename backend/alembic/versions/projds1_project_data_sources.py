"""project_data_sources (plan P4 — folder-pinned data sources)

Revision ID: projds1
Revises: worktask4
Create Date: 2026-07-14

Adds the plain link table pinning a Project to the data sources it works with.
A task run from the folder that names no source binds to these pins. Additive +
idempotent; feature gated by HYBRID_PROJECT_WORKSPACE (empty table = no-op).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'projds1'
down_revision: Union[str, None] = 'worktask4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("project_data_sources"):
        op.create_table(
            "project_data_sources",
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id")),
            sa.Column("data_source_id", sa.String(length=36), sa.ForeignKey("data_sources.id")),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("project_data_sources"):
        op.drop_table("project_data_sources")
