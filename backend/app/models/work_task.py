"""Durable Work Task Runtime (Phase 2).

A Work (Cowork) task is no longer a request-scoped completion. It is a durable
row (`work_tasks`) plus an append-only event log (`work_task_events`) that a
queued background worker advances. This is what makes Work a coworker:

  * survives disconnect / laptop close  (state lives in Postgres, not memory)
  * resume on any surface               (replay the event log)
  * safe concurrency for many users     (Redis claim-once + bounded runner)
  * schedulable                         (a trigger can spawn a run later)

Purely additive. Nothing reads these tables unless ``HYBRID_TASK_RUNTIME`` is on
and the `/api/tasks` routes are hit — Chat and reports are untouched. The event
log is the single source of truth for a task's progress; the client renders a
task by fetching its events (replay + poll), so a reconnect loses nothing.

Phase 2 ships the spine + a minimal runner. Phase 3 replaces the runner body
with the existing AgentV2 planner + run_team_fanout (no new engine).
"""
from sqlalchemy import Column, String, Text, Integer, JSON, ForeignKey, Index  # noqa: F401

from .base import BaseSchema


class WorkTask(BaseSchema):
    __tablename__ = "work_tasks"

    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False, index=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    # Optional Work-mode project this task belongs to (a folder of files/memory).
    project_id = Column(String(36), nullable=True, index=True)

    title = Column(String, nullable=True)
    prompt = Column(Text, nullable=False)
    # 'chat' | 'cowork' — cowork is the multi-step coworker path.
    mode = Column(String, nullable=False, default="cowork")
    # 'manual' | 'auto' | 'skip' — the autonomy gate (wired to approvals in Phase 4).
    autonomy = Column(String, nullable=False, default="manual")
    # OpenRouter model slug chosen for this task; NULL = org default (Phase 5).
    model_slug = Column(String, nullable=True)
    # Execution lane (Phase 6): 'native' (the AgentV2/BI engine — default, unchanged)
    # Historical values include 'openhands' (lane removed in v1.333.0 — old rows
    # keep the label). NULL/absent = native; new tasks are always 'native'.
    lane = Column(String, nullable=True, default="native")
    # Data sources this task targets (list of DataSource ids) — baked into the
    # task's report at run time. NULL/empty = no bound data (knowledge-only run).
    data_source_ids = Column(JSON, nullable=True)

    # Lifecycle: queued -> planning -> running -> awaiting_approval -> done | failed
    status = Column(String, nullable=False, default="queued", index=True)
    # The report this run produced its work in (Phase 3 wires the engine).
    result_report_id = Column(String(36), nullable=True)
    error = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_work_tasks_org_project", "organization_id", "project_id"),
        Index("ix_work_tasks_org_status", "organization_id", "status"),
    )


class WorkTaskEvent(BaseSchema):
    """Append-only event for a task. Ordered by ``seq`` within a task.

    Event ``type`` examples: created · status · plan · tool.progress ·
    cowork.approval_request · output · error · done. ``data`` is a small JSON
    payload the client renders. Never updated in place — resume = replay.
    """
    __tablename__ = "work_task_events"

    task_id = Column(String(36), ForeignKey("work_tasks.id"), nullable=False, index=True)
    organization_id = Column(String(36), nullable=False, index=True)
    seq = Column(Integer, nullable=False, default=0)
    type = Column(String, nullable=False)
    data = Column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_work_task_events_task_seq", "task_id", "seq"),
    )
