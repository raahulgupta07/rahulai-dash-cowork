"""
Redis-backed SSE frame buffer for reliable completion-stream resume
(HYBRID_STREAM_RESUME).

When a completion streams over SSE, every emitted frame is mirrored here (with a
monotonic id) so a client that drops (page refresh / network blip / backgrounded
mobile tab) can reconnect with ``Last-Event-ID`` and have the missed frames
replayed, then keep tailing the live buffer until the terminal ``[DONE]`` frame.

CROSS-WORKER: the app runs ``uvicorn --workers N``. The live agent task and a
reconnect request can land on DIFFERENT workers, so an in-process buffer would be
wrong. The buffer therefore lives in Redis (shared). It is OPT-IN via ``REDIS_URL``
and fully fail-soft — if Redis is unset/unreachable the buffer silently no-ops
(the stream still works; resume just isn't available). Mirrors the fail-soft
Redis pattern already used in ``app/ai/tools/confirmation.py``.

Everything here is only ever called when ``flags.STREAM_RESUME`` is ON, so the
flag-OFF stream path never touches Redis and stays byte-identical.
"""

import json
import logging
import os
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)

# Per-completion capped list of recent frames + a short "finished" marker key.
_FRAMES_KEY = "hybrid:stream:frames:{}"
_DONE_KEY = "hybrid:stream:done:{}"
_MAX_FRAMES = 500      # keep the last ~500 frames per completion
_TTL_SECONDS = 600     # 10 min — comfortably longer than a normal run + a reconnect

_redis = None
_redis_init = False


async def _get_redis():
    """Lazily connect to Redis (reusing the repo's redis.asyncio dep). Returns a
    client, or None → buffering disabled (fail-soft)."""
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
        logger.info("stream_buffer: using Redis-backed SSE resume buffer")
    except Exception as e:  # noqa: BLE001 - never raise into the stream path
        logger.warning("stream_buffer: Redis unavailable (%s); resume disabled", e)
        _redis = None
    return _redis


async def buffer_frame(completion_id: str, seq: int, frame: str) -> None:
    """Append one already-formatted SSE frame (with its ``id:`` line) to the
    per-completion buffer. Caps the list, refreshes the TTL, and flips the
    "finished" marker when the terminal ``[DONE]`` frame is seen. Fail-soft."""
    client = await _get_redis()
    if client is None:
        return
    try:
        fkey = _FRAMES_KEY.format(completion_id)
        await client.rpush(fkey, json.dumps({"seq": seq, "frame": frame}))
        await client.ltrim(fkey, -_MAX_FRAMES, -1)
        await client.expire(fkey, _TTL_SECONDS)
        if "data: [DONE]" in frame:
            dkey = _DONE_KEY.format(completion_id)
            await client.set(dkey, str(seq), ex=_TTL_SECONDS)
    except Exception:  # noqa: BLE001
        # A buffering failure must never break the live stream.
        pass


async def read_frames(completion_id: str) -> List[Tuple[int, str]]:
    """Return all buffered ``(seq, frame)`` for a completion, ordered by seq.
    Empty list when Redis is off/unreachable or nothing is buffered."""
    client = await _get_redis()
    if client is None:
        return []
    try:
        raw = await client.lrange(_FRAMES_KEY.format(completion_id), 0, -1)
    except Exception:  # noqa: BLE001
        return []
    out: List[Tuple[int, str]] = []
    for item in raw or []:
        try:
            rec = json.loads(item)
            out.append((int(rec["seq"]), rec["frame"]))
        except Exception:  # noqa: BLE001
            continue
    out.sort(key=lambda t: t[0])
    return out


async def is_finished(completion_id: str) -> bool:
    """True once the terminal ``[DONE]`` frame has been buffered for this
    completion (used to bound the reconnect tail loop). Fail-soft → False."""
    client = await _get_redis()
    if client is None:
        return False
    try:
        return bool(await client.get(_DONE_KEY.format(completion_id)))
    except Exception:  # noqa: BLE001
        return False
