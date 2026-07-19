"""Cross-worker job status for one-click artifact generation (Phase 0b).

Dashboard / slides generation is a long LLM pipeline (30–90s). Running it inside
the request holds the HTTP connection open past the reverse-proxy read timeout
(NPM/nginx default 60s) → the browser sees a 502 on the FIRST attempt even though
the backend finishes and persists the artifact (hence "refresh and it works").

Fix: the route kicks the build into a background task and returns immediately; the
frontend polls a status key. Because the background task may run on a different
uvicorn worker than the poll request, status MUST live in Redis (with an in-proc
dict fallback for single-worker / no-Redis dev). Mirrors the Redis pattern in
``app/ai/tools/confirmation.py``.
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Optional

logger = logging.getLogger(__name__)

_TTL = 900  # seconds — a build never legitimately outlives this
_KEY = "caij:{report_id}:{mode}"

# in-proc fallback (single-worker / no Redis) — keyed identically
_LOCAL: dict[str, dict] = {}

_redis = None
_redis_init = False


async def _get_redis():
    """Lazily connect to Redis; None → in-proc-only fallback."""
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
        logger.info("artifact_jobs: using Redis-backed cross-worker status")
    except Exception as e:  # noqa: BLE001 — never raise into the route
        logger.warning("artifact_jobs: Redis unavailable (%s); single-process only", e)
        _redis = None
    return _redis


def _k(report_id: str, mode: str) -> str:
    return _KEY.format(report_id=report_id, mode=mode)


async def set_job(report_id: str, mode: str, payload: dict) -> None:
    """Persist the job status (running | done | error) for a report+mode."""
    payload = {**payload, "ts": time.time(), "mode": mode}
    raw = json.dumps(payload)
    key = _k(report_id, mode)
    _LOCAL[key] = payload
    client = await _get_redis()
    if client is not None:
        try:
            await client.set(key, raw, ex=_TTL)
        except Exception as e:  # noqa: BLE001
            logger.warning("artifact_jobs: redis set failed %s", e)


async def get_job(report_id: str, mode: str) -> Optional[dict]:
    """Read the current job status, or None if there's no active/recent job."""
    key = _k(report_id, mode)
    client = await _get_redis()
    if client is not None:
        try:
            raw = await client.get(key)
            if raw is not None:
                return json.loads(raw)
        except Exception as e:  # noqa: BLE001
            logger.warning("artifact_jobs: redis get failed %s", e)
    return _LOCAL.get(key)


async def clear_job(report_id: str, mode: str) -> None:
    """Drop a finished job (called once the FE has consumed a terminal status)."""
    key = _k(report_id, mode)
    _LOCAL.pop(key, None)
    client = await _get_redis()
    if client is not None:
        try:
            await client.delete(key)
        except Exception:  # noqa: BLE001
            pass
