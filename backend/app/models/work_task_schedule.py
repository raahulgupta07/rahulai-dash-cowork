"""Scheduled Work Tasks (Phase 7 — cron-cadence task templates).

A Work (Cowork) task normally runs once, on demand. This is the durable
TEMPLATE that lets a task run on a schedule: a saved copy of a task's
request (prompt/mode/autonomy/model/data-sources) plus cron bookkeeping. A
scheduler sweep reads the enabled rows whose ``next_run_at`` is due and spawns
a fresh `work_tasks` row from the template — exactly as if a user had launched
it — recording the spawned id in ``last_task_id`` and rolling ``next_run_at``
forward to the next cron tick.

Purely additive. Nothing reads this table unless ``HYBRID_PROJECT_SCHEDULED``
is on upstream — the Task Runtime, Chat and reports are untouched. Editing a
schedule never touches a task already spawned from it; the spawned task is an
ordinary durable `work_tasks` row that advances on its own event log.
"""
from sqlalchemy import Column, String, Text, Boolean, DateTime, JSON, ForeignKey, Index  # noqa: F401

from .base import BaseSchema


class WorkTaskSchedule(BaseSchema):
    """A saved Work-task template that spawns a `work_tasks` row on a cron cadence.

    The task-template fields mirror `WorkTask` (prompt/mode/autonomy/model_slug/
    data_source_ids) so a spawn is a faithful copy of a manual launch. The
    schedule bookkeeping (``cron_expr``/``timezone``/``enabled``/``last_run_at``/
    ``next_run_at``/``last_task_id``) is owned by the scheduler sweep.
    """
    __tablename__ = "work_task_schedules"

    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False, index=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    # Optional Work-mode project this schedule (and its spawned tasks) belongs to.
    project_id = Column(String(36), nullable=True, index=True)

    # --- task template (mirrors WorkTask's request fields) ---
    title = Column(String, nullable=True)
    prompt = Column(Text, nullable=False)
    # 'chat' | 'cowork' — cowork is the multi-step coworker path.
    mode = Column(String, nullable=False, default="cowork")
    # 'manual' | 'auto' | 'skip' — the autonomy gate handed to the spawned task.
    autonomy = Column(String, nullable=False, default="manual")
    # OpenRouter model slug for the spawned task; NULL = org default.
    model_slug = Column(String, nullable=True)
    # Data sources the spawned task targets (list of DataSource ids). NULL/empty
    # = no bound data (knowledge-only run).
    data_source_ids = Column(JSON, nullable=True)

    # --- schedule bookkeeping ---
    # Standard 5-field cron, e.g. "0 8 * * 1" (08:00 every Monday).
    cron_expr = Column(String, nullable=False)
    timezone = Column(String, nullable=True, default="UTC")
    enabled = Column(Boolean, nullable=False, default=True, index=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True, index=True)
    # The most recent spawned work_tasks.id (echo — the sweep stamps it).
    last_task_id = Column(String(36), nullable=True)

    __table_args__ = (
        Index("ix_work_task_schedules_due", "enabled", "next_run_at"),
        Index("ix_work_task_schedules_org_project", "organization_id", "project_id"),
    )
