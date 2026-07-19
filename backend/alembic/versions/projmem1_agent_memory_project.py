"""add project_id to agent_memories (Phase 6: per-project memory)

Revision ID: projmem1
Revises: project1
Create Date: 2026-07-13

Per-project memory reuses the existing agent_memories rail. A memory pinned
to a Work-mode project folder carries project_id; recall surfaces it on runs
inside that project. Purely additive — nothing reads project_id unless
HYBRID_PROJECTS is on and the run's report carries a project_id. Idempotent
(column-existence guard).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'projmem1'
down_revision: Union[str, None] = 'project1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(inspector, table: str, col: str) -> bool:
    try:
        return any(c["name"] == col for c in inspector.get_columns(table))
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("agent_memories") and not _has_column(inspector, "agent_memories", "project_id"):
        op.add_column("agent_memories", sa.Column("project_id", sa.String(length=36), nullable=True))
        op.create_index("ix_agent_memories_org_project", "agent_memories", ["organization_id", "project_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("agent_memories") and _has_column(inspector, "agent_memories", "project_id"):
        try:
            op.drop_index("ix_agent_memories_org_project", table_name="agent_memories")
        except Exception:
            pass
        op.drop_column("agent_memories", "project_id")
