"""work_task_schedules (Phase 7 — scheduled Work tasks)

Revision ID: worktask3
Revises: worktask2
Create Date: 2026-07-13

Adds the `work_task_schedules` table: a saved Work-task template plus cron
bookkeeping that a scheduler sweep uses to spawn `work_tasks` rows on a cadence.
Purely additive — nothing reads it unless HYBRID_PROJECT_SCHEDULED is on.
Idempotent (table + per-index existence guards) so a re-run / partial apply is safe.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'worktask3'
down_revision: Union[str, None] = 'worktask2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("work_task_schedules"):
        op.create_table(
            "work_task_schedules",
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
            sa.Column("data_source_ids", sa.JSON(), nullable=True),
            sa.Column("cron_expr", sa.String(), nullable=False),
            sa.Column("timezone", sa.String(), nullable=True, server_default="UTC"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_task_id", sa.String(length=36), nullable=True),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_work_task_schedules_id", "work_task_schedules", ["id"], unique=True)
        op.create_index("ix_work_task_schedules_organization_id", "work_task_schedules", ["organization_id"])
        op.create_index("ix_work_task_schedules_project_id", "work_task_schedules", ["project_id"])
        op.create_index("ix_work_task_schedules_enabled", "work_task_schedules", ["enabled"])
        op.create_index("ix_work_task_schedules_next_run_at", "work_task_schedules", ["next_run_at"])

    # Composite indexes — guarded independently so re-running is a no-op.
    inspector = sa.inspect(bind)
    idx = {i["name"] for i in inspector.get_indexes("work_task_schedules")}
    if "ix_work_task_schedules_due" not in idx:
        op.create_index(
            "ix_work_task_schedules_due",
            "work_task_schedules",
            ["enabled", "next_run_at"],
        )
    if "ix_work_task_schedules_org_project" not in idx:
        op.create_index(
            "ix_work_task_schedules_org_project",
            "work_task_schedules",
            ["organization_id", "project_id"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("work_task_schedules"):
        op.drop_table("work_task_schedules")
