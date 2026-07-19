"""durable Work task runtime: work_tasks + work_task_events (Phase 2)

Revision ID: worktask1
Revises: projmem1
Create Date: 2026-07-13

Adds the two tables behind the durable Task Runtime. Purely additive — nothing
reads them unless HYBRID_TASK_RUNTIME is on and /api/tasks is hit. Idempotent
(table-existence guard) so a re-run / partial apply is safe.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'worktask1'
down_revision: Union[str, None] = 'projmem1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("work_tasks"):
        op.create_table(
            "work_tasks",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False),
            sa.Column("created_by", sa.String(length=36), nullable=True),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("title", sa.String(), nullable=True),
            sa.Column("prompt", sa.Text(), nullable=False),
            sa.Column("mode", sa.String(), nullable=False, server_default="cowork"),
            sa.Column("autonomy", sa.String(), nullable=False, server_default="manual"),
            sa.Column("model_slug", sa.String(), nullable=True),
            sa.Column("status", sa.String(), nullable=False, server_default="queued"),
            sa.Column("result_report_id", sa.String(length=36), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_work_tasks_id", "work_tasks", ["id"], unique=True)
        op.create_index("ix_work_tasks_organization_id", "work_tasks", ["organization_id"])
        op.create_index("ix_work_tasks_project_id", "work_tasks", ["project_id"])
        op.create_index("ix_work_tasks_status", "work_tasks", ["status"])
        op.create_index("ix_work_tasks_org_project", "work_tasks", ["organization_id", "project_id"])
        op.create_index("ix_work_tasks_org_status", "work_tasks", ["organization_id", "status"])

    if not inspector.has_table("work_task_events"):
        op.create_table(
            "work_task_events",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.Column("task_id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=36), nullable=False),
            sa.Column("seq", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("type", sa.String(), nullable=False),
            sa.Column("data", sa.JSON(), nullable=True),
            sa.ForeignKeyConstraint(["task_id"], ["work_tasks.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_work_task_events_id", "work_task_events", ["id"], unique=True)
        op.create_index("ix_work_task_events_task_id", "work_task_events", ["task_id"])
        op.create_index("ix_work_task_events_organization_id", "work_task_events", ["organization_id"])
        op.create_index("ix_work_task_events_task_seq", "work_task_events", ["task_id", "seq"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_task_events"):
        op.drop_table("work_task_events")
    if inspector.has_table("work_tasks"):
        op.drop_table("work_tasks")
