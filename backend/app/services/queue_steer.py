"""Queue & steer prompts during a running completion (HYBRID_QUEUE_STEER, OFF).

Upstream bagofwords #690 port. Typing while the agent is working no longer
dead-ends:

  * **Queue** — the prompt is parked on the report (a ``queued_prompts`` list in
    the report's generic ``config`` JSON bag, same bag the rolling-compaction
    peer uses for ``rolling_summary``). It runs automatically when the current
    completion finishes. Queued text stays OUT of the model's context window
    until it actually runs (it's never rendered into the message history — it's
    just a pending-prompt list).
  * **Steer** — the prompt is injected into the ALREADY-running completion at
    the next planner observation point via a Redis signal (``steer:{cid}``,
    read with GETDEL) with a visible ack. Requires Redis; without it steer is
    unavailable and the caller falls back to queueing.

Persistence: NO new table. The queue lives in ``report.config['queued_prompts']``
as a list of ``{id, content, created_at}`` (cap :data:`_MAX_QUEUED`). Writes
reassign the whole ``config`` dict so SQLAlchemy marks the JSON column dirty
(same discipline as ``rolling_compact._persist_summary``).

Redis is OPT-IN via ``REDIS_URL`` and fully fail-soft — mirrors
``app/services/stream_buffer.py``. When Redis is unset/unreachable: steer is
disabled (route returns ``accepted: false``), and the queue still works — it is
swept purely by the DB claim at run end.

Everything here is only reached when ``flags.QUEUE_STEER`` is ON. OFF ⇒ the
endpoints 404 and none of this runs (byte-identical).
"""
from __future__ import annotations

import asyncio
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_MAX_QUEUED = 10  # hard cap on parked prompts per report

# Redis keys.
_STEER_KEY = "hybrid:steer:{}"          # steer:{completion_id} -> steer text
_STEER_TTL = 600                        # 10 min — bounded to a normal run
_QSWEEP_KEY = "hybrid:qsweep:{}:{}"     # qsweep:{report_id}:{qid} claim guard
_QSWEEP_TTL = 60

_redis = None
_redis_init = False


async def _get_redis():
    """Lazily connect to Redis (mirrors stream_buffer). Returns a client or None
    → Redis-dependent features (steer signal, cross-worker claim guard) disabled
    but the DB-backed queue still works. Never raises."""
    global _redis, _redis_init
    if _redis_init:
        return _redis
    _redis_init = True
    url = os.environ.get("REDIS_URL")
    if not url:
        return None
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(url, encoding="utf-8", decode_responses=True)
        await client.ping()
        _redis = client
        logger.info("queue_steer: using Redis for steer signal + claim guard")
    except Exception as e:  # noqa: BLE001 — never raise into a route/stream
        logger.warning("queue_steer: Redis unavailable (%s); steer disabled", e)
        _redis = None
    return _redis


# ── Redis: steer signal ────────────────────────────────────────────────────

async def redis_available() -> bool:
    """True when a Redis client is reachable (steer can be offered)."""
    return (await _get_redis()) is not None


async def set_steer(completion_id: str, content: str) -> bool:
    """Park a steer instruction for an in-progress completion. Returns True on a
    successful write, False when Redis is unavailable / on any error."""
    client = await _get_redis()
    if client is None:
        return False
    try:
        await client.set(_STEER_KEY.format(completion_id), content, ex=_STEER_TTL)
        return True
    except Exception:  # noqa: BLE001
        return False


async def getdel_steer(completion_id: str) -> Optional[str]:
    """Atomically read+delete the steer instruction for a completion (so a signal
    is consumed exactly once). Returns the text or None. Fail-soft → None."""
    client = await _get_redis()
    if client is None:
        return None
    key = _STEER_KEY.format(completion_id)
    try:
        # GETDEL (Redis >= 6.2). Fall back to GET + DEL if the command is absent.
        try:
            return await client.getdel(key)
        except Exception:
            val = await client.get(key)
            if val is not None:
                await client.delete(key)
            return val
    except Exception:  # noqa: BLE001
        return None


async def _claim_qsweep(report_id: str, qid: str) -> bool:
    """Cross-worker claim guard for popping a queued prompt: SET NX on
    ``qsweep:{report_id}:{qid}``. Returns True if THIS caller won the claim.
    When Redis is unavailable returns True (single-effective-worker dev path —
    the DB pop+commit is then the only dedup, which is correct there)."""
    client = await _get_redis()
    if client is None:
        return True
    try:
        got = await client.set(_QSWEEP_KEY.format(report_id, qid), "1", nx=True, ex=_QSWEEP_TTL)
        return bool(got)
    except Exception:  # noqa: BLE001
        return True


# ── DB queue (report.config['queued_prompts']) ─────────────────────────────

def list_queued(report) -> List[Dict[str, Any]]:
    """Return the report's parked prompts (``[{id, content, created_at}]``), or
    ``[]``. Never raises."""
    try:
        cfg = getattr(report, "config", None) or {}
        q = cfg.get("queued_prompts") if isinstance(cfg, dict) else None
        return list(q) if isinstance(q, list) else []
    except Exception:
        return []


def _write_queued(report, items: List[Dict[str, Any]]) -> None:
    """Reassign report.config so the JSON column is marked dirty (mirrors
    rolling_compact._persist_summary). Never raises."""
    cfg = dict(getattr(report, "config", None) or {})
    cfg["queued_prompts"] = items
    report.config = cfg


async def add_queued(db, report, content: str) -> Optional[Dict[str, Any]]:
    """Append a parked prompt (capped at :data:`_MAX_QUEUED`) and commit. Returns
    the new item, or None if the queue is full / content is blank. Fail-soft."""
    text = (content or "").strip()
    if not text:
        return None
    items = list_queued(report)
    if len(items) >= _MAX_QUEUED:
        return None
    item = {"id": str(uuid.uuid4()), "content": text, "created_at": datetime.utcnow().isoformat()}
    items.append(item)
    _write_queued(report, items)
    await db.commit()
    return item


async def remove_queued(db, report, qid: str) -> bool:
    """Drop a parked prompt by id and commit. Returns True if something was
    removed. Fail-soft."""
    items = list_queued(report)
    kept = [it for it in items if str(it.get("id")) != str(qid)]
    if len(kept) == len(items):
        return False
    _write_queued(report, kept)
    await db.commit()
    return True


async def claim_next_queued(report_id: str) -> Optional[Dict[str, Any]]:
    """Atomically claim the FIRST parked prompt for a report so exactly one run
    fires for it. Opens its OWN fresh session (the caller's request/agent session
    holds a possibly-stale ``report`` — the queue may have been mutated by a
    different worker's POST). Steps: re-read the report fresh → if a queued item
    exists, win the Redis claim guard, pop index 0, reassign config, commit.
    Returns ``{id, content}`` when a run should be spawned, else None. Fail-soft.
    """
    from app.settings.database import create_async_session_factory
    from app.models.report import Report

    async_session = create_async_session_factory()
    async with async_session() as session:
        try:
            report = await session.get(Report, str(report_id))
            if report is None:
                return None
            items = list_queued(report)
            if not items:
                return None
            head = items[0]
            qid = str(head.get("id"))
            # Cross-worker guard: only the winner pops + spawns.
            if not await _claim_qsweep(str(report_id), qid):
                return None
            _write_queued(report, items[1:])
            await session.commit()
            return {"id": qid, "content": str(head.get("content") or "")}
        except Exception:  # noqa: BLE001
            try:
                await session.rollback()
            except Exception:
                pass
            logger.warning("queue_steer: claim_next_queued failed", exc_info=True)
            return None


# ── Background run of a claimed queued prompt ──────────────────────────────

# Strong refs to in-flight queued runs so a fire-and-forget task isn't GC'd
# mid-run (asyncio holds only a weak ref). Mirrors auto_artifact._BG_TASKS.
_BG_TASKS: "set[asyncio.Task]" = set()


async def _run_queued(*, report_id: str, organization_id: str, user_id: str, content: str) -> None:
    """Detached-session worker: run a claimed queued prompt through the SAME
    create path the FE uses (``create_completion_stream``), draining the SSE body
    so the agent runs to completion. The completion + blocks persist in the DB;
    the FE picks them up via its completions poll. When that run finishes it will
    itself claim the NEXT queued prompt (sequential drain). Fail-soft."""
    from app.settings.database import create_async_session_factory
    from app.models.organization import Organization
    from app.models.report import Report
    from app.models.user import User
    from app.services.completion_service import CompletionService
    from app.schemas.completion_v2_schema import CompletionCreate, PromptSchema

    async_session = create_async_session_factory()
    session = async_session()
    db = await session.__aenter__()
    try:
        report = await db.get(Report, str(report_id))
        organization = await db.get(Organization, str(organization_id))
        user = await db.get(User, str(user_id))
        if not all([report, organization, user]):
            return
        if getattr(report, "organization_id", None) != str(organization_id):
            return
        if getattr(report, "deleted_at", None) is not None:
            return
        cc = CompletionCreate(prompt=PromptSchema(content=content, mode="chat"))
        # create_completion_stream closes `db` itself (releases it before handing
        # back the StreamingResponse) and spawns the agent as a background task;
        # drain the body so the run streams through to completion.
        resp = await CompletionService().create_completion_stream(
            db, str(report_id), cc, user, organization,
        )
        async for _chunk in resp.body_iterator:
            pass
        logger.info("queue_steer: ran queued prompt for report %s", report_id)
    except Exception:  # noqa: BLE001 — never surface into the finishing stream
        logger.warning("queue_steer: queued run failed for report %s", report_id, exc_info=True)
    finally:
        # Idempotent — the callee already closed the session on the happy path;
        # this reclaims it on any early-exit / error path.
        try:
            await session.__aexit__(None, None, None)
        except Exception:
            pass


def schedule_queue_run(*, report_id: str, organization_id: str, user_id: str, content: str) -> None:
    """Fire-and-forget a background run of a claimed queued prompt. NEVER raises
    into the caller. The claim (``claim_next_queued``) must already have popped
    the item + committed BEFORE this is called."""
    try:
        task = asyncio.create_task(
            _run_queued(
                report_id=str(report_id),
                organization_id=str(organization_id),
                user_id=str(user_id),
                content=content,
            )
        )
        _BG_TASKS.add(task)
        task.add_done_callback(_BG_TASKS.discard)
    except Exception:  # noqa: BLE001
        logger.warning("queue_steer: scheduling queued run failed", exc_info=True)
