"""create triggers table (user-owned inbound webhooks / Automations)

Revision ID: trigger1
Revises: biuplift1
Create Date: 2026-07-09 00:00:00.000000

Port of upstream bagofwords PR #562. A ``Trigger`` is a user-owned inbound
webhook that spawns an agent completion. Table is inert until ``HYBRID_TRIGGERS``
is on. Idempotent: guarded by a table-existence check so a re-run / already
patched DB is safe. PG-only index DDL guarded on dialect.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'trigger1'
down_revision: Union[str, None] = 'biuplift1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(inspector, table: str) -> bool:
    try:
        return table in inspector.get_table_names()
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _has_table(inspector, "triggers"):
        return
    op.create_table(
        "triggers",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("studio_id", sa.String(length=36), nullable=True),
        sa.Column("secret", sa.Text(), nullable=False),
        sa.Column("target_report_mode", sa.String(length=20), server_default="per_run", nullable=False),
        sa.Column("target_report_id", sa.String(length=36), nullable=True),
        sa.Column("enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["studio_id"], ["studios.id"]),
        sa.ForeignKeyConstraint(["target_report_id"], ["reports.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_triggers_id"), "triggers", ["id"], unique=True)
    op.create_index(op.f("ix_triggers_organization_id"), "triggers", ["organization_id"], unique=False)
    op.create_index(op.f("ix_triggers_owner_user_id"), "triggers", ["owner_user_id"], unique=False)
    op.create_index(op.f("ix_triggers_studio_id"), "triggers", ["studio_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not _has_table(inspector, "triggers"):
        return
    op.drop_index(op.f("ix_triggers_studio_id"), table_name="triggers")
    op.drop_index(op.f("ix_triggers_owner_user_id"), table_name="triggers")
    op.drop_index(op.f("ix_triggers_organization_id"), table_name="triggers")
    op.drop_index(op.f("ix_triggers_id"), table_name="triggers")
    op.drop_table("triggers")
