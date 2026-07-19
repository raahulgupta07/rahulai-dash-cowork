"""create metrics_views table (declarative metrics-view Explore dashboard)

Revision ID: metricsview1
Revises: trigger1
Create Date: 2026-07-10 00:00:00.000000

A ``MetricsView`` is an org-scoped, declarative bundle of measures + dimensions
(+ an optional time dimension) stored as a ``config`` spec and rendered by the
native Explore surface. Table is inert until ``HYBRID_METRICS_VIEW`` is on.
Idempotent: guarded by a table-existence check so a re-run / already patched DB
is safe. Plain create_table (cross-dialect); index DDL is dialect-agnostic.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'metricsview1'
down_revision: Union[str, None] = 'trigger1'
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
    if _has_table(inspector, "metrics_views"):
        return
    op.create_table(
        "metrics_views",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("data_source_id", sa.String(length=36), nullable=True),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["data_source_id"], ["data_sources.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_metrics_views_id"), "metrics_views", ["id"], unique=True)
    op.create_index(op.f("ix_metrics_views_organization_id"), "metrics_views", ["organization_id"], unique=False)
    op.create_index(op.f("ix_metrics_views_data_source_id"), "metrics_views", ["data_source_id"], unique=False)
    op.create_index("ix_metrics_view_org_name", "metrics_views", ["organization_id", "name"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not _has_table(inspector, "metrics_views"):
        return
    op.drop_index("ix_metrics_view_org_name", table_name="metrics_views")
    op.drop_index(op.f("ix_metrics_views_data_source_id"), table_name="metrics_views")
    op.drop_index(op.f("ix_metrics_views_organization_id"), table_name="metrics_views")
    op.drop_index(op.f("ix_metrics_views_id"), table_name="metrics_views")
    op.drop_table("metrics_views")
