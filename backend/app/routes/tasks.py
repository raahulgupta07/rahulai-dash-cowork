"""Durable Work Task Runtime routes (Phase 2).

`/api/tasks` — create a Work task that runs in a queued background worker and
streams its progress into an append-only event log. Every handler is gated on
``flags.TASK_RUNTIME`` -> 404 when OFF (route mounted unconditionally, feature
invisible until the flag is on). Org-scoped; a caller only ever sees their own
org's tasks.

Phase 2 = the durable spine + a MINIMAL runner (advances status, emits a few
events) so resume/concurrency are provable end-to-end. Phase 3 swaps the runner
body for the existing AgentV2 planner + run_team_fanout — no new engine.

Concurrency notes:
  * The runner claims each task once via Redis (SET NX) so under `--workers 4`
    exactly one worker runs it. No Redis -> in-process guard (single-worker dev).
  * The event log is the source of truth: the client renders a task by fetching
    `/tasks/{id}/events?after=<seq>` (replay + poll), so a reconnect loses nothing.
"""
import os
import re
import json
import time
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.user import User
from app.models.organization import Organization
from app.models.work_task import WorkTask, WorkTaskEvent
from app.models.work_task_schedule import WorkTaskSchedule

logger = logging.getLogger("app.routes.tasks")

router = APIRouter(prefix="/tasks", tags=["tasks"])

# Strong refs to in-flight runner tasks so asyncio does not GC them mid-run.
_RUNNING: set = set()


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.TASK_RUNTIME)
    except Exception:
        return False


def _require_flag():
    if not _flag_on():
        raise HTTPException(status_code=404, detail="Not found")


def _task_dict(t: WorkTask) -> dict:
    return {
        "id": t.id,
        "project_id": t.project_id,
        "title": t.title,
        "prompt": t.prompt,
        "mode": t.mode,
        "autonomy": t.autonomy,
        "model_slug": t.model_slug,
        "lane": getattr(t, "lane", None) or "native",
        "data_source_ids": t.data_source_ids or [],
        "status": t.status,
        "result_report_id": t.result_report_id,
        "error": t.error,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
    }


def _event_dict(e: WorkTaskEvent) -> dict:
    return {
        "id": e.id,
        "seq": e.seq,
        "type": e.type,
        "data": e.data or {},
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


async def _next_seq(db: AsyncSession, task_id: str) -> int:
    res = await db.execute(
        select(func.coalesce(func.max(WorkTaskEvent.seq), -1)).where(WorkTaskEvent.task_id == task_id)
    )
    return int(res.scalar_one()) + 1


async def _append_event(db: AsyncSession, task: WorkTask, ev_type: str, data: Optional[dict] = None) -> WorkTaskEvent:
    seq = await _next_seq(db, task.id)
    ev = WorkTaskEvent(
        task_id=task.id,
        organization_id=task.organization_id,
        seq=seq,
        type=ev_type,
        data=data or {},
    )
    db.add(ev)
    return ev


# ---------------------------------------------------------------------------
# Claim-once (Redis SET NX; None -> in-process guard for single-worker dev)
# ---------------------------------------------------------------------------
_redis = None
_claimed_local: set = set()


async def _get_redis():
    global _redis
    if _redis is not None:
        return _redis
    url = os.environ.get("REDIS_URL")
    if not url:
        return None
    try:
        import redis.asyncio as aioredis
        _redis = aioredis.from_url(url, encoding="utf-8", decode_responses=True)
        return _redis
    except Exception:
        return None


async def _claim(task_id: str) -> bool:
    client = await _get_redis()
    if client is None:
        if task_id in _claimed_local:
            return False
        _claimed_local.add(task_id)
        return True
    try:
        # NX + 1h TTL so a crashed worker's claim eventually frees.
        got = await client.set(f"worktask:claim:{task_id}", "1", nx=True, ex=3600)
        return bool(got)
    except Exception:
        # Redis hiccup -> fall back to local guard (never double-run in one worker).
        if task_id in _claimed_local:
            return False
        _claimed_local.add(task_id)
        return True


# ---------------------------------------------------------------------------
# Production guardrails (Phase 9 — gated on flags.TASK_HARDENING; OFF = no caps,
# byte-identical to today). A per-org concurrency cap keeps a burst of tasks
# from fanning out unbounded LLM/agent work; a per-task wall-clock deadline and
# an idle sweep reclaim runs that hang or park on approval forever.
# ---------------------------------------------------------------------------
_MAX_CONCURRENT = int(os.environ.get("WORKTASK_MAX_CONCURRENT_PER_ORG", "5") or "5")
_MAX_RUNTIME_S = int(os.environ.get("WORKTASK_MAX_RUNTIME_SECONDS", "1800") or "1800")
_APPROVAL_TIMEOUT_S = int(os.environ.get("WORKTASK_APPROVAL_TIMEOUT_SECONDS", "900") or "900")
_STALL_TIMEOUT_S = int(os.environ.get("WORKTASK_STALL_TIMEOUT_SECONDS", "1200") or "1200")
# Phase 10 (Track D hardening): ops-tunable caps on the auto-config pipeline
# (P4-P9). Bound how much a single task may auto-bind / auto-scope so a bad
# prompt can't drag in the whole catalog. Set to 0 to disable that auto-step.
_AUTO_MAX_SOURCES = int(os.environ.get("WORKTASK_AUTO_MAX_SOURCES", "5") or "5")
_AUTO_MAX_SCOPE_TABLES = int(os.environ.get("WORKTASK_AUTO_MAX_SCOPE_TABLES", "12") or "12")
_running_local: dict = {}  # org_id -> in-flight count (no-Redis fallback)


def _hardening_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.TASK_HARDENING)
    except Exception:
        return False


async def _incr_running(org_id: str) -> int:
    """Bump the per-org in-flight counter, returning the new value. Redis when
    available (correct across workers/replicas), else a per-process dict."""
    client = await _get_redis()
    if client is None:
        _running_local[org_id] = _running_local.get(org_id, 0) + 1
        return _running_local[org_id]
    try:
        n = await client.incr(f"worktask:running:{org_id}")
        await client.expire(f"worktask:running:{org_id}", 6 * 3600)  # self-heal a leaked counter
        return int(n)
    except Exception:
        _running_local[org_id] = _running_local.get(org_id, 0) + 1
        return _running_local[org_id]


async def _decr_running(org_id: str):
    client = await _get_redis()
    if client is None:
        _running_local[org_id] = max(0, _running_local.get(org_id, 0) - 1)
        return
    try:
        n = await client.decr(f"worktask:running:{org_id}")
        if n < 0:  # never let it go negative
            await client.set(f"worktask:running:{org_id}", 0)
    except Exception:
        _running_local[org_id] = max(0, _running_local.get(org_id, 0) - 1)


async def _unclaim(task_id: str):
    """Release a claim so a requeued task can be picked up again (over-cap path)."""
    _claimed_local.discard(task_id)
    client = await _get_redis()
    if client is None:
        return
    try:
        await client.delete(f"worktask:claim:{task_id}")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Background runner (Phase 3 — drives the REAL engine)
# ---------------------------------------------------------------------------
# Engine events worth mirroring into the durable log. High-frequency token
# deltas (block.upsert) are intentionally skipped so the log stays a readable
# per-step trace, not a raw stream dump.
_MIRROR_EVENTS = {
    "plan", "tool.progress", "tool.error", "tool.confirmation",
    "cowork.approval_request", "cowork.approval_resolved", "auto_model",
    # Low-frequency tool lifecycle (once per tool call) — safe via the generic
    # branch. High-frequency block.upsert content streaming is handled selectively.
    "tool.started", "tool.finished",
}
_MIRROR_CAP = 300  # runaway backstop per run
_CID_RE = re.compile(r'"confirmation_id"\s*:\s*"([^"]+)"')
_SKILL_TOOLS = {"load_skill", "run_skill_file"}


def _collect_skills(payload, out):
    """Best-effort: pull skill name(s) from a tool.started payload into `out`.

    tool.started carries {"tool_name","arguments"}. For skill tools we read the
    skill name from arguments; for a team fan-out we pull each role's skills.
    Never raises — the caller wraps this and the run must survive any shape.
    """
    if not isinstance(payload, dict):
        return
    tool = payload.get("tool_name")
    args = payload.get("arguments")
    if not isinstance(args, dict):
        return
    if tool in _SKILL_TOOLS:
        name = args.get("skill_name") or args.get("skill") or args.get("name")
        if isinstance(name, str) and name.strip():
            out.append(name.strip())
    if tool == "run_team":
        for role in (args.get("roles") or []):
            if isinstance(role, dict):
                for sk in (role.get("skills") or []):
                    if isinstance(sk, str) and sk.strip():
                        out.append(sk.strip())

# v1.333.0: OpenHands lane helpers removed.


def _source_picker_on() -> bool:
    # P5 needs BOTH the resolver (to enumerate) and the picker (to choose).
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.SOURCE_PICKER) and bool(flags.SOURCE_RESOLVER)
    except Exception:
        return False


def _workspace_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.PROJECT_WORKSPACE)
    except Exception:
        return False


async def _project_pinned_source_ids(project_id) -> list:
    """P4: data sources pinned to this folder (org-scoped via the project).

    Returns the pinned, non-deleted data-source ids. Fail-soft → []. Only read
    when the workspace flag is on, so byte-identical when off.
    """
    if not project_id or not _workspace_on():
        return []
    try:
        from sqlalchemy import select
        from app.dependencies import async_session_maker
        from app.models.data_source import DataSource
        from app.models.project_data_source_association import project_data_source_association
        async with async_session_maker() as s:
            rows = (await s.execute(
                select(DataSource.id)
                .join(
                    project_data_source_association,
                    project_data_source_association.c.data_source_id == DataSource.id,
                )
                .where(
                    project_data_source_association.c.project_id == str(project_id),
                    DataSource.deleted_at.is_(None),
                )
            )).scalars().all()
        return [str(r) for r in rows]
    except Exception:
        return []


async def _auto_pick_sources(org, *, prompt: str, project_id) -> list:
    """P5: pick relevant data sources for a task that named none. Fail-soft → [].

    (Folder pins are handled earlier in ``_run_task`` — P4 — and short-circuit
    this path, so this only runs when a folder pinned nothing.)
    """
    try:
        from app.dependencies import async_session_maker
        from app.ai.runner.source_resolver import resolve_sources
        from app.ai.runner.source_picker import pick_sources
        async with async_session_maker() as s:
            catalog = await resolve_sources(
                db=s, organization=org, project_id=project_id
            )
        picked = pick_sources(prompt=prompt, sources=catalog, max_pick=_AUTO_MAX_SOURCES)
        # Only data_source ids are queryable bindings for a report; files reach
        # the task via the project folder, not report.data_sources.
        ds_by_id = {c.get("id"): c for c in (catalog or []) if isinstance(c, dict)}
        return [pid for pid in picked
                if ds_by_id.get(pid, {}).get("kind") == "data_source"]
    except Exception:
        return []


def _auto_scope_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.AUTO_SCOPE)
    except Exception:
        return False


def _auto_runtime_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.AUTO_RUNTIME)
    except Exception:
        return False


def _unified_surface_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.UNIFIED_SURFACE)
    except Exception:
        return False


def _lead_default_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.LEAD_DEFAULT)
    except Exception:
        return False


def _looks_multipart(text: str) -> bool:
    """Heuristic: is this ask worth a lead + specialist team?

    A trivial single-step lookup ("how many rows in each table? one-line
    answer") should NOT trigger run_team + an approval gate. Only nudge the
    lead-agent/team path when the ask actually reads as multi-part. Fail-open
    to True on any error so we never silently drop the team path for a real
    task. Cheap, deterministic, no LLM.
    """
    try:
        t = (text or "").strip().lower()
        if not t:
            return False
        # Long asks are usually genuinely multi-part.
        words = [w for w in t.split() if w]
        if len(words) >= 18:
            return True
        # Multiple questions or explicit step chaining.
        if t.count("?") >= 2 or ";" in t:
            return True
        # Coordinating/deliverable markers that imply several pieces of work.
        markers = (
            " and then ", " then ", " and also ", " as well as ",
            " compare ", " versus ", " vs ", " breakdown by ", " across ",
            " build ", " create a ", " generate ", " deck", " dashboard",
            " report and ", " forecast ", " plus ", " for each of ",
        )
        if any(m in f" {t} " for m in markers):
            return True
        return False
    except Exception:
        return True


async def _auto_scope_tables(*, prompt: str, ds_ids: list) -> list:
    """P6: relevant active-table names across the bound sources. Fail-soft → []."""
    try:
        if not ds_ids:
            return []
        from sqlalchemy import select
        from app.dependencies import async_session_maker
        from app.models.datasource_table import DataSourceTable
        from app.ai.runner.scope_resolver import scope_tables
        async with async_session_maker() as s:
            rows = (await s.execute(
                select(DataSourceTable).where(
                    DataSourceTable.datasource_id.in_([str(x) for x in ds_ids]),
                    DataSourceTable.is_active.is_(True),
                )
            )).scalars().all()
        tables = []
        for r in rows:
            desc = None
            if isinstance(getattr(r, "metadata_json", None), dict):
                desc = r.metadata_json.get("description")
            tables.append({"name": r.name, "description": desc})
        return scope_tables(prompt=prompt, tables=tables, max_tables=_AUTO_MAX_SCOPE_TABLES)
    except Exception:
        return []


def _parse_sse_block(text: str):
    """Parse one SSE block ('event: <t>\\ndata: <json>\\n\\n') → (event_type, data_dict).
    Returns (None, None) for the '[DONE]' sentinel or unparseable blocks."""
    ev = None
    data = None
    for line in text.splitlines():
        if line.startswith("event:"):
            ev = line[6:].strip()
        elif line.startswith("data:"):
            raw = line[5:].strip()
            if raw == "[DONE]":
                return "__done__", None
            try:
                data = json.loads(raw)
            except Exception:
                data = None
    return ev, data


async def _set_status(task_id: str, status: str, *, error: str = None, result_report_id: str = None):
    """Update a task's terminal-ish fields in a fresh session, appending a status event."""
    from app.dependencies import async_session_maker
    async with async_session_maker() as s:
        t = await s.get(WorkTask, task_id)
        if not t or t.deleted_at:
            return
        t.status = status
        if error is not None:
            t.error = error[:2000]
        if result_report_id is not None:
            t.result_report_id = result_report_id
        await _append_event(s, t, "status", {"status": status})
        await s.commit()


async def _resolve_model_id(db: AsyncSession, org_id: str, ref: Optional[str]) -> str:
    """Resolve a per-task model reference to the value the engine expects.

    Accepts the sentinels `auto`/`moa`, a model DB-row id, OR an OpenRouter slug
    (e.g. `moonshotai/kimi-k2.6`) — the picker can send whichever it has. Returns
    the model ROW id (what `get_model_by_id` matches) or `auto` when unknown, so
    an unrecognised model never hard-fails a task (it just uses the org default)."""
    if not ref or ref in ("auto", "moa"):
        return ref or "auto"
    from app.models.llm_model import LLMModel
    from app.models.llm_provider import LLMProvider
    from sqlalchemy import or_ as _or
    row = (await db.execute(
        select(LLMModel).join(LLMProvider, LLMProvider.id == LLMModel.provider_id).where(
            LLMProvider.organization_id == org_id,
            LLMModel.is_enabled.is_(True),
            _or(LLMModel.id == ref, LLMModel.model_id == ref),
        ).limit(1)
    )).scalars().first()
    return str(row.id) if row else "auto"


async def _append_raw(task_id: str, org_id: str, ev_type: str, data: dict):
    """Append one event without needing the task object loaded (uses task_id + org_id)."""
    from app.dependencies import async_session_maker
    async with async_session_maker() as s:
        seq = await _next_seq(s, task_id)
        s.add(WorkTaskEvent(task_id=task_id, organization_id=org_id, seq=seq, type=ev_type, data=data or {}))
        await s.commit()


async def _safe_append(task_id: str, org_id: str, ev_type: str, data: dict):
    """Phase 10: fail-soft event append for the auto-config pipeline — a failed
    telemetry write (P5-P9) must NEVER fail the task it is only describing."""
    try:
        await _append_raw(task_id, org_id, ev_type, data)
    except Exception as e:
        logger.warning("work task %s: auto-config emit '%s' failed: %s", task_id, ev_type, e)


async def _get_org_openrouter(db: AsyncSession, org_id: str):
    """(api_key, base_url) for the org's OpenRouter provider, decrypted. The key is
    used ONLY inside the create-conversation request to the sidecar (agent.llm) and
    is never logged. Returns (None, base_url) if no OpenRouter provider configured."""
    from app.models.llm_provider import LLMProvider
    rows = (await db.execute(
        select(LLMProvider).where(
            LLMProvider.organization_id == org_id,
            LLMProvider.deleted_at.is_(None),
        )
    )).unique().scalars().all()
    for p in rows:
        blob = f"{(p.name or '')} {(getattr(p, 'provider_type', '') or '')}".lower()
        if "openrouter" in blob:
            try:
                k, _ = p.decrypt_credentials()
                key = k if isinstance(k, str) else (k.get("api_key") if isinstance(k, dict) else None)
                if key:
                    return key, "https://openrouter.ai/api/v1"
            except Exception:
                pass
    return None, "https://openrouter.ai/api/v1"


# v1.333.0: _oh_text/_feed_openhands_workspace/_run_openhands_lane removed with OpenHands.


async def _run_task(task_id: str, org_id: str):
    """Run a durable Work task through the REAL agent engine.

    Sequence (mirrors the normal chat path, driven from a background task):
      1. create a cowork Report bound to the task's project
      2. drive `create_completion_stream` and mirror each engine SSE event into
         the append-only log (plan / tool.progress / approvals / …)
      3. on finish, attach the answer + result_report_id; status → done | failed

    No new engine, no new LLM path — this reuses the exact AgentV2 wiring the
    chat UI uses (model routing, clients, ACL, sense-making), so OpenRouter and
    every flag behave identically.
    """
    if not await _claim(task_id):
        return
    # Phase 9: per-org concurrency cap. Over the cap -> release the claim and
    # leave the task queued; the idle sweep re-dispatches it when a slot frees.
    _counted = False
    if _hardening_on():
        _n = await _incr_running(org_id)
        if _n > _MAX_CONCURRENT:
            await _decr_running(org_id)
            await _unclaim(task_id)
            logger.info("work task %s deferred: org %s at concurrency cap (%s)",
                        task_id, org_id, _MAX_CONCURRENT)
            return
        _counted = True
    from app.dependencies import async_session_maker
    from app.models.user import User as _User
    from app.models.organization import Organization as _Org

    try:
        # ---- load task + principals ---------------------------------------
        async with async_session_maker() as s:
            task = await s.get(WorkTask, task_id)
            if not task or task.deleted_at:
                return
            prompt = task.prompt
            mode = task.mode or "cowork"
            autonomy = task.autonomy if task.autonomy in ("manual", "auto", "skip") else "manual"
            model_slug = task.model_slug
            project_id = task.project_id
            lane = (getattr(task, "lane", None) or "native")
            ds_ids = [str(x) for x in (task.data_source_ids or []) if x]
            title = task.title or (prompt[:80] if prompt else "Task")
            created_by = task.created_by
            user = await s.get(_User, created_by) if created_by else None
            org = await s.get(_Org, org_id)
            # touch ids so the objects carry loaded scalars across the stream call
            _ = (user.id if user else None, org.id if org else None)

        if not user or not org:
            await _append_raw(task_id, org_id, "error", {"message": "task has no runnable user/org"})
            await _set_status(task_id, "failed", error="missing user or organization")
            return

        # Phase 9 (Track D): track what the P4-P8 auto-hooks decide so the unified
        # surface can read it out as one consolidated auto-plan below.
        _auto = {"sources": False, "scope": [], "autonomy": False, "lane": False}

        # v1.333.0: auto-lane + OpenHands lane dispatch removed — every task runs native.

        # Phase 4 (Project Folder workspace): folder-pinned data sources. When the
        # task named NO source and its folder pins sources, bind to the pins —
        # the folder's declared scope. Independent of the P5 picker flag; gated on
        # PROJECT_WORKSPACE (empty pins → no-op, byte-identical off).
        if not ds_ids:
            pinned = await _project_pinned_source_ids(project_id)
            if pinned:
                ds_ids = pinned[:_AUTO_MAX_SOURCES] if _AUTO_MAX_SOURCES > 0 else pinned
                _auto["sources"] = True
                await _safe_append(task_id, org_id, "sources.pinned",
                                   {"data_source_ids": ds_ids})

        # Phase 5 (Track B): auto source picker. When the task named NO data
        # sources, resolve the catalog and auto-pick the relevant ones from the
        # prompt so a non-technical task still gets its data instead of running
        # blind. Only fills an EMPTY selection — an explicit choice is preserved.
        # Byte-identical when SOURCE_PICKER is off (guard short-circuits first).
        if not ds_ids and _source_picker_on() and _AUTO_MAX_SOURCES > 0:
            picked = await _auto_pick_sources(org, prompt=prompt, project_id=project_id)
            if picked:
                ds_ids = picked
                _auto["sources"] = True
                await _safe_append(task_id, org_id, "sources.autopicked",
                                   {"data_source_ids": ds_ids})

        # Phase 6 (Track B): auto table scope. Enumerate the bound sources' active
        # tables and, when a clear relevant SUBSET matches the prompt, append a
        # compact grounding line so the agent focuses instead of scanning the whole
        # schema. Only narrows on a proper subset (scope_resolver returns [] for
        # all/none). Byte-identical when AUTO_SCOPE off (guard short-circuits).
        if ds_ids and _auto_scope_on() and _AUTO_MAX_SCOPE_TABLES > 0:
            scoped = await _auto_scope_tables(prompt=prompt, ds_ids=ds_ids)
            if scoped:
                _auto["scope"] = scoped
                prompt = (prompt or "") + (
                    "\n\n[SCOPE] For this task, focus on these tables: "
                    + ", ".join(scoped)
                    + ". Ignore unrelated tables unless the answer requires them."
                )
                await _safe_append(task_id, org_id, "sources.scoped",
                                   {"tables": scoped})

        # Phase 7 (Track C): auto autonomy (approval leash). The column default is
        # "manual", so we can't tell "caller chose manual" from "unset" by value —
        # so ONLY a plain "manual" is auto-eligible. When AUTO_RUNTIME is on,
        # classify the task and relax purely read-only analysis to "auto"; risky/
        # outward tasks stay "manual". Never auto-picks "skip". Fail-soft → manual.
        # Byte-identical when AUTO_RUNTIME off (guard short-circuits first).
        if autonomy == "manual" and _auto_runtime_on():
            try:
                from app.ai.runner.runtime_router import classify_autonomy
                picked_autonomy = classify_autonomy(prompt=prompt)
            except Exception:
                picked_autonomy = "manual"
            if picked_autonomy != autonomy:
                autonomy = picked_autonomy
                _auto["autonomy"] = True
                await _safe_append(task_id, org_id, "runtime.autonomy",
                                   {"autonomy": autonomy})

        # Phase 9 (Track D): unified surface. Read out the consolidated auto-plan
        # (lane / sources / scope / autonomy) as ONE event so the one-box UX can
        # show a non-technical user how the task will run. Additive read-only over
        # the auto-hooks above; no behaviour change. Byte-identical when off.
        if _unified_surface_on():
            await _safe_append(task_id, org_id, "runtime.autoplan", {
                "lane": lane,
                "autonomy": autonomy,
                "data_source_ids": ds_ids,
                "scoped_tables": _auto["scope"],
                "auto_configured": {
                    "sources": _auto["sources"],
                    "scope": bool(_auto["scope"]),
                    "autonomy": _auto["autonomy"],
                },
            })

        # Phase (Advanced): lead agent by default. Nudges the planner to dispatch
        # a lead + team via run_team for multi-part Work/Cowork tasks instead of
        # running solo, instead of requiring an explicit team pick. Native lane
        # only (openhands-lane tasks already returned above). Fail-soft: any
        # error just skips the hint and the task runs solo as before.
        # Byte-identical when LEAD_DEFAULT is off (guard short-circuits first).
        # Triviality guard: a single-step lookup should not spin up a team +
        # an approval gate that parks the task. Only nudge the lead/team path
        # when the ask actually reads as multi-part.
        if (mode == "cowork" and lane == "native" and _lead_default_on()
                and _looks_multipart(prompt)):
            try:
                prompt = (prompt or "") + (
                    "\n\n[LEAD] Act as a lead agent: for any multi-part task, "
                    "design a small team of specialist sub-agents (use the "
                    "run_team tool), assign each a role, and merge their work. "
                    "Route data/analysis roles to the native lane and coding "
                    "roles to the coder lane."
                )
                await _safe_append(task_id, org_id, "lead.dispatched",
                                   {"mode": mode, "lane": lane})
            except Exception:
                pass

        # ---- 1. create the report (cowork, bound to the project) ----------
        await _set_status(task_id, "planning")
        from app.services.report_service import ReportService
        from app.schemas.report_schema import ReportCreate
        async with async_session_maker() as s:
            u = await s.get(_User, created_by)
            o = await s.get(_Org, org_id)
            # autonomy -> report.approval_mode: cowork mode makes the gate read
            # report.approval_mode directly (manual gates every tool, auto gates
            # only unsafe/outward actions, skip runs freely).
            rc = ReportCreate(
                title=title, data_sources=ds_ids, mode="cowork",
                approval_mode=autonomy, project_id=project_id,
            )
            report = await ReportService().create_report(s, rc, u, o)  # commits internally
            report_id = str(report.id)
        await _append_raw(task_id, org_id, "report.created", {"report_id": report_id})
        await _set_status(task_id, "running", result_report_id=report_id)

        # ---- 2. drive the engine + mirror events --------------------------
        from app.services.completion_service import CompletionService
        from app.schemas.completion_schema import CompletionCreate
        from app.schemas.completion_schema import PromptSchema

        async with async_session_maker() as s:
            resolved_model_id = await _resolve_model_id(s, org_id, model_slug)
        cc = CompletionCreate(prompt=PromptSchema(
            content=prompt, mode=mode, model_id=resolved_model_id,
        ))
        if model_slug:
            await _append_raw(task_id, org_id, "model", {
                "requested": model_slug, "used_auto": resolved_model_id == "auto",
            })

        system_completion_id = None
        mirrored = 0
        # Dedup guard: a plan/decision block upserts many times as it finalizes;
        # only append when its (id, status) changes. Skills used this run are
        # accumulated from tool lifecycle events and summarized at finalize.
        seen_blocks = {}
        skills_used = []
        stream_errored = None
        # Phase 9: wall-clock deadline. Time parked on an approval doesn't count
        # (that's the idle sweep's job), so the deadline only fires on active run.
        _deadline = (time.monotonic() + _MAX_RUNTIME_S) if _hardening_on() else None
        _parked = False
        _timed_out = False
        # dedicated session for the stream call — the callee closes it itself
        cs = async_session_maker()
        db2 = await cs.__aenter__()
        try:
            u2 = await db2.get(_User, created_by)
            o2 = await db2.get(_Org, org_id)
            resp = await CompletionService().create_completion_stream(
                db2, report_id, cc, u2, o2,
            )
            buf = ""
            async for chunk in resp.body_iterator:
                if isinstance(chunk, (bytes, bytearray)):
                    chunk = chunk.decode("utf-8", "replace")
                buf += chunk
                # SSE blocks are separated by a blank line
                while "\n\n" in buf:
                    if _deadline and not _parked and time.monotonic() > _deadline:
                        stream_errored = stream_errored or "task exceeded max runtime deadline"
                        _timed_out = True
                        break
                    block, buf = buf.split("\n\n", 1)
                    ev, data = _parse_sse_block(block)
                    if ev is None:
                        continue
                    if ev == "__done__":
                        buf = ""
                        break
                    if ev == "completion.started" and isinstance(data, dict):
                        system_completion_id = (data.get("data") or {}).get("system_completion_id") or system_completion_id
                    elif ev == "completion.error":
                        stream_errored = json.dumps((data or {}).get("data") or {})[:500]
                    elif ev == "cowork.approval_request":
                        # The agent is parked waiting for a decision — reflect that
                        # in the durable status so the UI can prompt + the /approvals
                        # endpoint can resolve it (cross-worker via Redis).
                        payload = (data or {}).get("data") if isinstance(data, dict) else None
                        payload = payload if isinstance(payload, dict) else {}
                        # confirmation_id is load-bearing (the /approvals endpoint
                        # keys on it) — pull it straight from the raw block if the
                        # structured parse missed it, so a chunk-boundary quirk can
                        # never strand the task without a resolvable id.
                        if not payload.get("confirmation_id"):
                            m = _CID_RE.search(block)
                            if m:
                                payload = {**payload, "confirmation_id": m.group(1)}
                        await _append_raw(task_id, org_id, ev, payload)
                        await _set_status(task_id, "awaiting_approval")
                        _parked = True
                        mirrored += 1
                    elif ev == "cowork.approval_resolved":
                        payload = (data or {}).get("data") if isinstance(data, dict) else None
                        await _append_raw(task_id, org_id, ev, payload if isinstance(payload, dict) else {})
                        await _set_status(task_id, "running")
                        _parked = False
                        mirrored += 1
                    elif ev == "block.upsert":
                        # Selective: mirror ONLY finalized plan/decision blocks so
                        # the durable trace carries the reasoning steps without the
                        # flood of streaming content-block token deltas.
                        try:
                            blk = ((data or {}).get("data") or {}).get("block") or {}
                            st = blk.get("status")
                            if (blk.get("source_type") in ("plan", "decision")
                                    and st in ("completed", "final", None)
                                    and mirrored < _MIRROR_CAP):
                                bid = blk.get("id")
                                if seen_blocks.get(bid) != st:
                                    seen_blocks[bid] = st
                                    await _append_raw(task_id, org_id, "block.upsert", {"block": {
                                        k: blk.get(k) for k in (
                                            "id", "source_type", "status", "title",
                                            "icon", "content", "tasks", "reasoning",
                                            "block_index")
                                    }})
                                    mirrored += 1
                        except Exception:
                            continue
                    elif ev in _MIRROR_EVENTS and mirrored < _MIRROR_CAP:
                        payload = (data or {}).get("data") if isinstance(data, dict) else None
                        payload = payload if isinstance(payload, dict) else {}
                        # Capture skill usage at tool.started (carries arguments;
                        # tool.finished may not). Best-effort, never breaks the run.
                        if ev == "tool.started":
                            try:
                                _collect_skills(payload, skills_used)
                            except Exception:
                                pass
                        await _append_raw(task_id, org_id, ev, payload)
                        mirrored += 1
                if _timed_out:
                    break
        finally:
            try:
                await cs.__aexit__(None, None, None)
            except Exception:
                pass

        # ---- 3. finalize from the persisted answer ------------------------
        # The answer lands as the last non-plan CompletionBlock; the block write
        # can lag the [DONE] sentinel slightly, so poll briefly for the flush.
        # system_completion_id may not have been captured from the stream, so
        # resolve the system completion from the report as the source of truth.
        from sqlalchemy import select as _select
        from app.models.completion import Completion as _Completion
        from app.models.completion_block import CompletionBlock as _Block
        answer = None
        final_status = None
        for _ in range(10):  # ~10s max for the flush
            async with async_session_maker() as s:
                if not system_completion_id:
                    sysc = (await s.execute(
                        _select(_Completion).where(
                            _Completion.report_id == report_id, _Completion.role == "system")
                        .order_by(_Completion.created_at.desc())
                    )).scalars().first()
                    system_completion_id = str(sysc.id) if sysc else None
                    final_status = sysc.status if sysc else None
                else:
                    comp = await s.get(_Completion, system_completion_id)
                    final_status = comp.status if comp is not None else None
                if system_completion_id:
                    rows = (await s.execute(
                        _select(_Block).where(_Block.completion_id == system_completion_id)
                        .order_by(_Block.block_index.asc())
                    )).scalars().all()
                    ans_blocks = [b for b in rows if (b.source_type or "") != "plan" and (b.content or "").strip()]
                    if ans_blocks:
                        answer = ans_blocks[-1].content
            if answer or final_status == "error":
                break
            await asyncio.sleep(1.0)

        # Skills-used rollup (fail-soft): a compact summary of the skills the run
        # actually invoked, so the durable trace surfaces them without a migration.
        if skills_used:
            try:
                await _append_raw(task_id, org_id, "skills.used",
                                  {"skills": sorted(set(skills_used))})
            except Exception:
                pass

        if stream_errored or final_status == "error":
            await _append_raw(task_id, org_id, "error", {"message": stream_errored or "engine reported an error"})
            await _set_status(task_id, "failed", error=stream_errored or "engine error")
        else:
            await _append_raw(task_id, org_id, "answer", {
                "report_id": report_id,
                "content": (answer or "")[:4000],
            })
            # Write-back to project memory: a first-party project note so the
            # project remembers what this task produced. write_memory() forces
            # scope='project'/status='approved' + project_id set when project_id
            # is passed (avoids the org-wide-leak; project_id is never NULL here).
            if project_id and answer:
                try:
                    from app.ai.brain.agent_memory import write_memory
                    async with async_session_maker() as s:
                        o = await s.get(_Org, org_id)
                        mem_id = await write_memory(
                            s, organization=o,
                            text=f'Task "{title}": {(answer or "")[:600]}',
                            mem_key=f"task: {title[:60]}",
                            project_id=project_id,
                        )
                    if mem_id:
                        await _append_raw(task_id, org_id, "memory.written",
                                          {"memory_id": mem_id, "project_id": project_id})
                except Exception:
                    logger.exception("work task %s memory write-back failed", task_id)
            await _append_raw(task_id, org_id, "done", {"report_id": report_id})
            await _set_status(task_id, "done", result_report_id=report_id)

    except Exception as e:  # fail-soft: record the failure, never crash the worker
        logger.exception("work task %s failed", task_id)
        try:
            await _append_raw(task_id, org_id, "error", {"message": str(e)[:500]})
            await _set_status(task_id, "failed", error=str(e))
        except Exception:
            pass
    finally:
        _claimed_local.discard(task_id)
        if _counted:
            try:
                await _decr_running(org_id)
            except Exception:
                pass


def _schedule_run(task_id: str, org_id: str):
    try:
        task = asyncio.create_task(_run_task(task_id, org_id))
        _RUNNING.add(task)
        task.add_done_callback(_RUNNING.discard)
    except RuntimeError:
        # No running loop (shouldn't happen inside a request) — skip; the task
        # stays 'queued' and a future sweep/retry can pick it up.
        logger.warning("no event loop to schedule work task %s", task_id)


async def sweep_stale_work_tasks():
    """Phase 9 idle sweep (scheduler job, every ~5m). Self-gates on
    ``flags.TASK_HARDENING`` (cheap no-op when off). Two jobs:

      1. Reap stuck tasks: an ``awaiting_approval`` task whose last event is older
         than the approval timeout, or a ``planning``/``running`` task whose last
         event is older than the stall timeout, is failed with a clear reason.
         Last-*event* time (not ``work_tasks.updated_at``) is the progress signal
         — an actively-working run appends events without changing its status.
      2. Re-dispatch queued tasks up to the per-org concurrency cap, so a task
         that was deferred at claim time (org at cap) eventually runs.

    Opens its own session, never raises (mirrors the other scheduler sweeps)."""
    if not _hardening_on():
        return
    # One worker/replica per fire (shared jobstore runs the job in every worker).
    from app.core.scheduler import claim_scheduled_run
    if not await asyncio.to_thread(claim_scheduled_run, "work_task_idle_sweep"):
        return
    from app.dependencies import async_session_maker
    now = datetime.utcnow()
    appr_cut = now - timedelta(seconds=_APPROVAL_TIMEOUT_S)
    stall_cut = now - timedelta(seconds=_STALL_TIMEOUT_S)
    try:
        async with async_session_maker() as s:
            last_ev = (
                select(WorkTaskEvent.task_id, func.max(WorkTaskEvent.created_at).label("last"))
                .group_by(WorkTaskEvent.task_id).subquery()
            )
            rows = (await s.execute(
                select(WorkTask, last_ev.c.last)
                .join(last_ev, last_ev.c.task_id == WorkTask.id, isouter=True)
                .where(
                    WorkTask.deleted_at.is_(None),
                    WorkTask.status.in_(("planning", "running", "awaiting_approval")),
                )
            )).all()
            reaped = 0
            for t, last in rows:
                ref = last or t.updated_at
                if ref is None:
                    continue
                if ref.tzinfo is not None:
                    ref = ref.replace(tzinfo=None)
                if t.status == "awaiting_approval" and ref < appr_cut:
                    t.status = "failed"
                    t.error = "approval timed out"
                    await _append_event(s, t, "status", {"status": "failed", "reason": "approval_timeout"})
                    reaped += 1
                elif t.status in ("planning", "running") and ref < stall_cut:
                    t.status = "failed"
                    t.error = "run stalled (no progress past timeout)"
                    await _append_event(s, t, "status", {"status": "failed", "reason": "stall_timeout"})
                    reaped += 1
            await s.commit()

        # Re-dispatch queued tasks under the per-org cap (DB-count based, no
        # dependence on the Redis counter so it self-heals any drift).
        async with async_session_maker() as s:
            arows = (await s.execute(
                select(WorkTask.organization_id, func.count()).where(
                    WorkTask.deleted_at.is_(None),
                    WorkTask.status.in_(("planning", "running", "awaiting_approval")),
                ).group_by(WorkTask.organization_id)
            )).all()
            active = {o: int(c) for o, c in arows}
            queued = (await s.execute(
                select(WorkTask).where(
                    WorkTask.deleted_at.is_(None),
                    WorkTask.status == "queued",
                ).order_by(WorkTask.created_at.asc()).limit(200)
            )).scalars().all()
        dispatched = 0
        for t in queued:
            org = t.organization_id
            if active.get(org, 0) >= _MAX_CONCURRENT:
                continue
            active[org] = active.get(org, 0) + 1
            _schedule_run(t.id, org)
            dispatched += 1
        if reaped or dispatched:
            logger.info("work-task sweep: reaped=%s re-dispatched=%s", reaped, dispatched)
    except Exception:
        logger.exception("sweep_stale_work_tasks failed")


# ---------------------------------------------------------------------------
# Scheduled tasks (Phase 7 — gated on flags.PROJECT_SCHEDULED). A saved template
# spawns a durable work_tasks row on a cron cadence; the scheduler sweep drives
# it. Purely additive — the manual-launch path is unchanged.
# ---------------------------------------------------------------------------
def _schedules_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.PROJECT_SCHEDULED)
    except Exception:
        return False


def _cron_next_run(cron_expr: str, tz_name: Optional[str] = "UTC", after=None):
    """Next fire time (tz-aware UTC-comparable) for a standard 5-field cron, or
    None if the expression is invalid. Reuses APScheduler's CronTrigger (already
    a dependency) — no new cron lib."""
    from apscheduler.triggers.cron import CronTrigger
    try:
        trig = CronTrigger.from_crontab(cron_expr, timezone=(tz_name or "UTC"))
    except Exception:
        return None
    now = after or datetime.now(timezone.utc)
    try:
        return trig.get_next_fire_time(None, now)
    except Exception:
        return None


def _schedule_dict(sch: WorkTaskSchedule) -> dict:
    return {
        "id": sch.id,
        "project_id": sch.project_id,
        "title": sch.title,
        "prompt": sch.prompt,
        "mode": sch.mode,
        "autonomy": sch.autonomy,
        "model_slug": sch.model_slug,
        "data_source_ids": sch.data_source_ids or [],
        "cron_expr": sch.cron_expr,
        "timezone": sch.timezone,
        "enabled": bool(sch.enabled),
        "last_run_at": sch.last_run_at.isoformat() if sch.last_run_at else None,
        "next_run_at": sch.next_run_at.isoformat() if sch.next_run_at else None,
        "last_task_id": sch.last_task_id,
        "created_at": sch.created_at.isoformat() if sch.created_at else None,
    }


async def dispatch_due_task_schedules():
    """Phase 7 scheduler job (~every 1m). Self-gates on flags.PROJECT_SCHEDULED.
    Spawns a durable work_tasks row from each enabled, due schedule (exactly as a
    manual launch would), rolls ``next_run_at`` forward, and kicks the runner.
    Opens its own session; never raises."""
    if not _schedules_on():
        return
    # One worker/replica per fire — every worker's AsyncIOScheduler runs jobs from
    # the shared jobstore, so without this a schedule spawns N duplicate tasks.
    from app.core.scheduler import claim_scheduled_run
    if not await asyncio.to_thread(claim_scheduled_run, "work_task_schedule_dispatch"):
        return
    from app.dependencies import async_session_maker
    now = datetime.now(timezone.utc)
    try:
        spawned = []
        async with async_session_maker() as s:
            due = (await s.execute(
                select(WorkTaskSchedule).where(
                    WorkTaskSchedule.deleted_at.is_(None),
                    WorkTaskSchedule.enabled.is_(True),
                    WorkTaskSchedule.next_run_at.isnot(None),
                    WorkTaskSchedule.next_run_at <= now,
                ).limit(100)
            )).scalars().all()
            for sch in due:
                task = WorkTask(
                    organization_id=sch.organization_id,
                    created_by=sch.created_by,
                    project_id=sch.project_id,
                    title=sch.title or (sch.prompt[:80] if sch.prompt else "Scheduled task"),
                    prompt=sch.prompt,
                    mode=sch.mode if sch.mode in ("chat", "cowork") else "cowork",
                    autonomy=sch.autonomy if sch.autonomy in ("manual", "auto", "skip") else "manual",
                    model_slug=sch.model_slug,
                    data_source_ids=sch.data_source_ids,
                    status="queued",
                )
                s.add(task)
                await s.flush()
                await _append_event(s, task, "created", {
                    "prompt": sch.prompt, "mode": task.mode, "autonomy": task.autonomy,
                    "scheduled": True, "schedule_id": sch.id,
                })
                sch.last_run_at = now
                sch.last_task_id = task.id
                sch.next_run_at = _cron_next_run(sch.cron_expr, sch.timezone, now)
                spawned.append((task.id, sch.organization_id))
            await s.commit()
        for tid, oid in spawned:
            _schedule_run(tid, oid)
        if spawned:
            logger.info("task-schedule dispatch: spawned=%s", len(spawned))
    except Exception:
        logger.exception("dispatch_due_task_schedules failed")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@router.post("", response_model=dict)
async def create_task(
    body: dict = Body(...),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    prompt = (body.get("prompt") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")
    mode = body.get("mode") or "cowork"
    autonomy = body.get("autonomy") or "manual"
    task = WorkTask(
        organization_id=str(organization.id),
        created_by=str(current_user.id),
        project_id=(body.get("project_id") or None),
        title=(prompt[:80] if prompt else None),
        prompt=prompt,
        mode=mode if mode in ("chat", "cowork") else "cowork",
        autonomy=autonomy if autonomy in ("manual", "auto", "skip") else "manual",
        model_slug=(body.get("model_slug") or None),
        lane="native",  # v1.333.0: OpenHands lane removed — native only
        data_source_ids=([str(x) for x in body.get("data_sources")] if isinstance(body.get("data_sources"), list) else None),
        status="queued",
    )
    db.add(task)
    await db.flush()
    await _append_event(db, task, "created", {"prompt": prompt, "mode": task.mode, "autonomy": task.autonomy, "lane": task.lane})
    await db.commit()
    await db.refresh(task)
    # Kick the runner (returns immediately; the task runs in the background).
    _schedule_run(task.id, str(organization.id))
    return _task_dict(task)


@router.get("/models", response_model=List[dict])
async def list_task_models(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Models a task may run on — every enabled OpenRouter model in the org
    (Kimi K2, GLM, Gemini, Claude, …) plus the `auto` sentinel. The Work
    composer populates its per-task picker from this. Declared before the
    `/{task_id}` routes so the static path isn't captured as a task id."""
    _require_flag()
    from app.models.llm_model import LLMModel
    from app.models.llm_provider import LLMProvider
    rows = (await db.execute(
        select(LLMModel).join(LLMProvider, LLMProvider.id == LLMModel.provider_id).where(
            LLMProvider.organization_id == str(organization.id),
            LLMModel.is_enabled.is_(True),
            LLMModel.deleted_at.is_(None),
        ).order_by(LLMModel.is_default.desc(), LLMModel.model_id.asc())
    )).scalars().all()
    out = [{"id": "auto", "slug": "auto", "label": "Auto (recommended)", "is_default": False}]
    for m in rows:
        out.append({
            "id": str(m.id),
            "slug": m.model_id,
            "label": m.name or m.model_id,
            "is_default": bool(m.is_default),
        })
    return out


# --- Scheduled tasks (Phase 7). Declared before /{task_id} so the static
#     `/schedules` path isn't captured as a task id. Gated on PROJECT_SCHEDULED. ---
def _require_schedules():
    if not _schedules_on():
        raise HTTPException(status_code=404, detail="Not found")


@router.post("/schedules", response_model=dict)
async def create_schedule(
    body: dict = Body(...),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    _require_schedules()
    prompt = (body.get("prompt") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")
    cron_expr = (body.get("cron_expr") or "").strip()
    tz_name = (body.get("timezone") or "UTC").strip() or "UTC"
    nxt = _cron_next_run(cron_expr, tz_name)
    if nxt is None:
        raise HTTPException(status_code=400, detail="cron_expr is invalid (expected 5-field cron)")
    mode = body.get("mode") or "cowork"
    autonomy = body.get("autonomy") or "manual"
    sch = WorkTaskSchedule(
        organization_id=str(organization.id),
        created_by=str(current_user.id),
        project_id=(body.get("project_id") or None),
        title=(body.get("title") or (prompt[:80] if prompt else None)),
        prompt=prompt,
        mode=mode if mode in ("chat", "cowork") else "cowork",
        autonomy=autonomy if autonomy in ("manual", "auto", "skip") else "manual",
        model_slug=(body.get("model_slug") or None),
        data_source_ids=([str(x) for x in body.get("data_sources")] if isinstance(body.get("data_sources"), list) else None),
        cron_expr=cron_expr,
        timezone=tz_name,
        enabled=bool(body.get("enabled", True)),
        next_run_at=nxt,
    )
    db.add(sch)
    await db.commit()
    await db.refresh(sch)
    return _schedule_dict(sch)


@router.get("/schedules", response_model=List[dict])
async def list_schedules(
    project_id: Optional[str] = None,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    _require_schedules()
    q = select(WorkTaskSchedule).where(
        WorkTaskSchedule.organization_id == str(organization.id),
        WorkTaskSchedule.deleted_at.is_(None),
    )
    if project_id:
        q = q.where(WorkTaskSchedule.project_id == project_id)
    q = q.order_by(WorkTaskSchedule.created_at.desc()).limit(200)
    rows = (await db.execute(q)).scalars().all()
    return [_schedule_dict(x) for x in rows]


async def _get_owned_schedule(db: AsyncSession, schedule_id: str, org_id: str) -> WorkTaskSchedule:
    res = await db.execute(
        select(WorkTaskSchedule).where(
            WorkTaskSchedule.id == schedule_id,
            WorkTaskSchedule.organization_id == org_id,
            WorkTaskSchedule.deleted_at.is_(None),
        )
    )
    x = res.scalar_one_or_none()
    if not x:
        raise HTTPException(status_code=404, detail="Not found")
    return x


@router.patch("/schedules/{schedule_id}", response_model=dict)
async def update_schedule(
    schedule_id: str,
    body: dict = Body(default={}),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Enable/disable or edit a schedule. Recomputes ``next_run_at`` whenever the
    cron/timezone changes or the schedule is re-enabled."""
    _require_flag()
    _require_schedules()
    sch = await _get_owned_schedule(db, schedule_id, str(organization.id))
    recompute = False
    if "prompt" in body and (body.get("prompt") or "").strip():
        sch.prompt = body["prompt"].strip()
    if "title" in body:
        sch.title = body.get("title") or None
    if "model_slug" in body:
        sch.model_slug = body.get("model_slug") or None
    if "autonomy" in body and body.get("autonomy") in ("manual", "auto", "skip"):
        sch.autonomy = body["autonomy"]
    if "cron_expr" in body and (body.get("cron_expr") or "").strip():
        sch.cron_expr = body["cron_expr"].strip()
        recompute = True
    if "timezone" in body and (body.get("timezone") or "").strip():
        sch.timezone = body["timezone"].strip()
        recompute = True
    if "enabled" in body:
        was = bool(sch.enabled)
        sch.enabled = bool(body["enabled"])
        if sch.enabled and not was:
            recompute = True
    if recompute:
        nxt = _cron_next_run(sch.cron_expr, sch.timezone)
        if nxt is None:
            raise HTTPException(status_code=400, detail="cron_expr is invalid (expected 5-field cron)")
        sch.next_run_at = nxt
    await db.commit()
    await db.refresh(sch)
    return _schedule_dict(sch)


@router.delete("/schedules/{schedule_id}", response_model=dict)
async def delete_schedule(
    schedule_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    _require_schedules()
    sch = await _get_owned_schedule(db, schedule_id, str(organization.id))
    sch.deleted_at = datetime.utcnow()
    sch.enabled = False
    await db.commit()
    return {"status": "deleted", "id": schedule_id}


@router.get("", response_model=List[dict])
async def list_tasks(
    project_id: Optional[str] = None,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    q = select(WorkTask).where(
        WorkTask.organization_id == str(organization.id),
        WorkTask.deleted_at.is_(None),
    )
    if project_id:
        q = q.where(WorkTask.project_id == project_id)
    q = q.order_by(WorkTask.created_at.desc()).limit(100)
    rows = (await db.execute(q)).scalars().all()
    return [_task_dict(t) for t in rows]


async def _get_owned_task(db: AsyncSession, task_id: str, org_id: str) -> WorkTask:
    res = await db.execute(
        select(WorkTask).where(
            WorkTask.id == task_id,
            WorkTask.organization_id == org_id,
            WorkTask.deleted_at.is_(None),
        )
    )
    t = res.scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404, detail="Not found")
    return t


@router.get("/{task_id}", response_model=dict)
async def get_task(
    task_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    t = await _get_owned_task(db, task_id, str(organization.id))
    return _task_dict(t)


@router.get("/{task_id}/events", response_model=dict)
async def get_task_events(
    task_id: str,
    after: int = -1,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Replay + poll: returns events with seq > `after` (pass the last seq you
    have, or -1 for the full log). The client re-fetches until status is
    terminal — a reconnect just replays from -1 and loses nothing."""
    _require_flag()
    t = await _get_owned_task(db, task_id, str(organization.id))
    res = await db.execute(
        select(WorkTaskEvent)
        .where(WorkTaskEvent.task_id == task_id, WorkTaskEvent.seq > after)
        .order_by(WorkTaskEvent.seq.asc())
    )
    evs = res.scalars().all()
    return {
        "task_id": t.id,
        "status": t.status,
        "events": [_event_dict(e) for e in evs],
    }


@router.get("/{task_id}/outputs", response_model=dict)
async def get_task_outputs(
    task_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Deliverables a task produced: the artifacts (dashboards/decks) built in
    its report + any downloadable files. Reuses the same artifact query the
    report page uses — no separate store."""
    _require_flag()
    t = await _get_owned_task(db, task_id, str(organization.id))
    rid = t.result_report_id
    artifacts, files = [], []
    if rid:
        from app.services.artifact_service import ArtifactService
        arts = await ArtifactService().list_by_report(db, rid)
        artifacts = [{
            "id": a.id, "title": a.title, "mode": a.mode,
            "status": a.status,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        } for a in arts if (a.status or "") != "failed"]

        from app.models.file import File
        from app.models.report_file_association import report_file_association
        rows = (await db.execute(
            select(File)
            .join(report_file_association, report_file_association.c.file_id == File.id)
            .where(report_file_association.c.report_id == rid, File.deleted_at.is_(None))
            .order_by(File.created_at.desc())
        )).scalars().all()
        files = [{
            "id": f.id, "filename": f.filename, "content_type": f.content_type,
            "download_url": f"/api/files/{f.id}/content",
        } for f in rows]
    return {"task_id": t.id, "report_id": rid, "artifacts": artifacts, "files": files}


@router.post("/{task_id}/approvals/{confirmation_id}", response_model=dict)
async def respond_approval(
    task_id: str,
    confirmation_id: str,
    body: dict = Body(default={}),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Answer a pending approval for a task. Resolves the engine's confirmation
    (reusing the exact `resolve_confirmation` the chat UI uses) — cross-worker
    safe via Redis — so the parked agent unblocks and continues. The engine then
    emits `cowork.approval_resolved`, which the runner mirrors + flips the task
    back to `running`."""
    _require_flag()
    t = await _get_owned_task(db, task_id, str(organization.id))  # ownership gate
    approved = bool(body.get("approved"))
    always = bool(body.get("always"))
    from app.ai.tools.confirmation import resolve_confirmation
    ok = resolve_confirmation(confirmation_id, {"approved": approved, "always": always})
    # Record who answered in the durable log regardless (audit trail).
    await _append_event(db, t, "approval.response", {
        "confirmation_id": confirmation_id, "approved": approved, "always": always,
        "by": str(current_user.id),
    })
    await db.commit()
    if not ok:
        raise HTTPException(status_code=404, detail="Confirmation not found or expired")
    return {"status": "ok", "approved": approved}
