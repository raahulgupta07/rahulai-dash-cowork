"""create projects + project_files tables (Phase 5: Work-mode project folders)

Revision ID: project1
Revises: report_config1
Create Date: 2026-07-13

A Project is a lightweight user-created folder (name + notes + attached
files) for the Work (cowork) surface. `project_files` is a plain link table
(project_id, file_id) — mirrors `report_file_association`. Purely additive;
nothing reads either table unless HYBRID_PROJECTS is on. Idempotent
(table-existence guard, mirrors fileref1).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'project1'
down_revision: Union[str, None] = 'report_config1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(inspector, table: str) -> bool:
    try:
        return inspector.has_table(table)
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _has_table(inspector, "projects"):
        op.create_table(
            "projects",
            sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
            sa.Column("organization_id", sa.String(length=36), sa.ForeignKey("organizations.id"), nullable=False, index=True),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("notes", sa.String(), nullable=True),
            sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
        )

    if not _has_table(inspector, "project_files"):
        op.create_table(
            "project_files",
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id")),
            sa.Column("file_id", sa.String(length=36), sa.ForeignKey("files.id")),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _has_table(inspector, "project_files"):
        op.drop_table("project_files")
    if _has_table(inspector, "projects"):
        op.drop_table("projects")
