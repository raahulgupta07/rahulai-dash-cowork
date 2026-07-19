"""Governed-data broker — worker-independent fenced data access (HYBRID_GOVERNED_DATA_TOOL).

P1 of the cloud-OpenCode plan. An agent sandbox (OpenCode / OpenHands / terminal)
must query governed data (warehouse / Power BI) WITHOUT the credentials ever
entering the sandbox. The terminal query proxy already does this, but it reuses a
*process-local* live-client registry — a proxied query that lands on a different
uvicorn worker misses the registry and falls back. This broker removes that
limitation: it **reconstructs** the fenced client from the token's scope on ANY
worker, so it is correct under ``--workers N`` with no sticky routing.

Flow:
    agent tool:  query_governed_data(data_source_id, query)
               → POST {token, data_source_id, query} to /internal/governed/query
    broker:      validate token  (HMAC + Redis scope + allow-list + rate-limit,
                                   reuses terminal_query_proxy)
               → load DataSource ORG-SCOPED + the run's user (fresh session)
               → construct_clients(user) → build_proxy_clients
                 (AST read-only guard + per-user apply_row_filter + caps)  [SAME
                 approved path — no second executor, RLS cannot be skipped]
               → run the query → capped parquet → back

Security invariants (do not weaken):
  * Creds NEVER cross into the sandbox — only a scoped, expiring HMAC token does,
    and the error strings returned to the sandbox are GENERIC (the detailed driver
    exception, which can embed host/db/DSN, is logged app-side only).
  * The DataSource is loaded **org-scoped** from the token's org_id — a token can
    never reach a data source outside its own org, even with a guessed id.
  * RLS cannot be bypassed — apply_row_filter runs inside build_proxy_clients with
    the token's user, exactly like the in-process cell path.
  * Read-only is enforced by a POSITIVE broker gate (`_looks_read_only`: the query
    must START with a read keyword and be single-statement) BEFORE the connector's
    own read-only path (AST guard + physical barrier for the PG/MySQL families).
    The positive gate is the barrier that holds for every connector — including
    DuckDB snapshots, where the AST denylist alone would miss COPY/ATTACH/PRAGMA.
  * Row/byte caps at the boundary; over-cap → clean rejection.
  * Fail-CLOSED: any bad/expired token, cross-org id, unknown data source, a
    non-read query, or error → a rejection ({"ok": false, ...}). Never raises out
    of run_governed_query.

Known bounded staleness: the per-process reconstructed-client cache (`_CACHE`,
300s TTL) embeds the access decision + row filter resolved at first build, so a
mid-token permission/RLS change is not reflected until the entry ages out (capped
by the 600s token TTL). Acceptable given the short token lifetime.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import re
import time
from typing import Any, Dict, List, Optional

from app.ai.code_execution import terminal_query_proxy as tqp

logger = logging.getLogger(__name__)

# Positive read-only gate. A governed query must START with one of these keywords
# (SQL SELECT/WITH/… plus DAX EVALUATE/DEFINE) AND be a single statement — so
# write/DDL/side-effect primitives that the connector-specific denylist can miss
# (DuckDB COPY / ATTACH / INSTALL / LOAD / EXPORT / PRAGMA / VACUUM, or any
# stacked `…; DROP …`) are rejected at the broker before the query is ever run.
_READ_FIRST_KEYWORDS = {
    "SELECT", "WITH", "VALUES", "TABLE", "SHOW", "EXPLAIN", "DESCRIBE", "DESC",
    "EVALUATE", "DEFINE",  # DAX (Power BI executeQueries is read-only by protocol)
}
_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)


def _looks_read_only(query: Any) -> bool:
    """True only if `query` is a single read statement. Fail-CLOSED (False) on
    anything unexpected. Conservative by design: an over-strict reject is safe."""
    s = str(query or "")
    # Strip comments so a leading comment can't hide the real first keyword.
    s = _BLOCK_COMMENT_RE.sub(" ", s)
    s = _LINE_COMMENT_RE.sub(" ", s)
    s = s.strip()
    if not s:
        return False
    # Reject stacked statements: any ';' that is not pure trailing whitespace.
    body = s[:-1] if s.endswith(";") else s
    if ";" in body:
        return False
    first = re.split(r"[\s(]+", s, 1)[0].upper().lstrip("(")
    return first in _READ_FIRST_KEYWORDS

# Reconstructed wrapped-client cache, keyed (token_id, data_source_id). Live DB
# clients can't be serialized to Redis, so this is a per-process cache; a miss on
# any worker simply rebuilds (worker-independent, just slightly slower). Short TTL
# so a revoked token's clients age out.
_CACHE: Dict[str, Any] = {}
_CACHE_TTL_S = 300


def _cache_key(token_id: str, ds_id: str) -> str:
    return "%s::%s" % (token_id, ds_id)


def _cache_gc() -> None:
    now = time.time()
    for k in [k for k, v in _CACHE.items() if v[1] <= now]:
        _CACHE.pop(k, None)


async def mint_governed_token(
    *,
    org_id: Optional[str],
    user_id: Optional[str],
    data_source_ids: List[str],
    ttl_s: int = tqp._DEFAULT_TTL_S,
    max_queries: int = tqp._DEFAULT_MAX_QUERIES,
) -> tqp.RunToken:
    """Mint a governed-data capability token scoped to {org, user, allowed data
    source ids}. The allow-list IS the set of data_source_ids the sandbox may
    query; org/user pin reconstruction. Never raises."""
    ids = [str(x) for x in (data_source_ids or []) if x]
    return await tqp.mint_run_token(
        org_id=org_id,
        user_id=user_id,
        allowed_client_keys=ids,          # the broker's "client_key" == data_source_id
        ttl_s=ttl_s,
        max_queries=max_queries,
        extra_scope={"data_source_ids": ids},
    )


async def revoke_governed_token(token_id: Optional[str]) -> None:
    """Revoke the token + drop its reconstructed clients. Never raises."""
    await tqp.revoke_run_token(token_id)
    if token_id:
        for k in [k for k in _CACHE if k.startswith("%s::" % token_id)]:
            _CACHE.pop(k, None)


async def _reconstruct_wrapped(org_id: str, user_id: Optional[str], ds_id: str) -> Optional[Dict[str, Any]]:
    """Build the fenced, RLS-wrapped clients for one data source, org-scoped.

    Returns the wrapped-client dict, or None (fail-closed) if the data source is
    not in the token's org or anything errors."""
    try:
        from sqlalchemy import select
        from app.dependencies import async_session_maker
        from app.services.data_source_service import DataSourceService
        from app.models.data_source import DataSource
        from app.models.user import User

        async with async_session_maker() as db:
            # ORG-SCOPED load — a token can never reach outside its own org.
            ds = (
                await db.execute(
                    select(DataSource).where(
                        DataSource.id == ds_id,
                        DataSource.organization_id == str(org_id),
                    )
                )
            ).scalar_one_or_none()
            if ds is None:
                logger.info("governed_broker: data source %s not in org %s → deny", ds_id, org_id)
                return None
            user = None
            if user_id and user_id != "anon":
                user = (
                    await db.execute(select(User).where(User.id == str(user_id)))
                ).scalar_one_or_none()
            # SAME approved path: build the per-user clients, then wrap them with
            # the read-only guard + per-user row filter + caps.
            ds_clients = await DataSourceService().construct_clients(db, ds, user)
            if not ds_clients:
                return None
            wrapped = tqp.build_proxy_clients(ds_clients, captured_queries=[])
            return wrapped or None
    except Exception as e:  # noqa: BLE001 - fail-closed
        logger.info("governed_broker: reconstruct failed ds=%s err=%s", ds_id, repr(e)[:200])
        return None


async def _get_wrapped(token_id: str, org_id: str, user_id: Optional[str], ds_id: str) -> Optional[Dict[str, Any]]:
    _cache_gc()
    ck = _cache_key(token_id, ds_id)
    hit = _CACHE.get(ck)
    if hit is not None and hit[1] > time.time():
        return hit[0]
    wrapped = await _reconstruct_wrapped(org_id, user_id, ds_id)
    if wrapped is not None:
        _CACHE[ck] = (wrapped, time.time() + _CACHE_TTL_S)
    return wrapped


def _pick_client(wrapped: Dict[str, Any]) -> Optional[Any]:
    """Choose a client to run the query. For a single data source every wrapped
    client points at the same backing store, so the first query-capable one is
    correct. Returns None if none is query-capable."""
    for c in wrapped.values():
        if c is not None and hasattr(c, "execute_query"):
            return c
    return None


async def run_governed_query(token: Any, data_source_id: Any, query: Any) -> Dict[str, Any]:
    """Validate → reconstruct → fenced-run → capped parquet. The endpoint body.

    Returns {"ok": True, parquet_b64, rows, truncated} or {"ok": False, error}.
    Never raises (fail-closed)."""
    t0 = time.monotonic()
    ds_id = str(data_source_id or "")
    # 1. Authenticate (HMAC + Redis scope + allow-list[data_source_id] + rate-limit).
    scope = await tqp.validate_and_count(token, ds_id)
    if scope is None:
        return {"ok": False, "error": "unauthorized or over-limit"}
    token_id = scope.get("_token_id") or ""
    org_id = scope.get("org_id")
    user_id = scope.get("user_id")
    if not org_id:
        return {"ok": False, "error": "unscoped token"}

    # 1b. Positive read-only gate — reject anything that isn't a single read
    #     statement BEFORE touching a client (closes DuckDB COPY/ATTACH/PRAGMA and
    #     stacked-write holes the connector denylist can miss). Fail-closed.
    if not _looks_read_only(query):
        logger.info(
            "governed_broker audit deny token=%s org=%s ds=%s q=%s reason=not-read-only",
            token_id, org_id, ds_id, tqp.sql_hash(query),
        )
        return {"ok": False, "error": "only read-only queries are allowed"}

    # 2. Reconstruct the fenced clients for this data source (org-scoped, cached).
    wrapped = await _get_wrapped(token_id, org_id, user_id, ds_id)
    if not wrapped:
        return {"ok": False, "error": "data source unavailable"}
    client = _pick_client(wrapped)
    if client is None:
        return {"ok": False, "error": "no query-capable client"}

    # 3. Cap + run through the fenced path (read-only guard + row filter live
    #    inside client.execute_query). execute_query is sync → off the loop.
    capped = tqp.cap_sql(str(query or ""))
    try:
        df = await asyncio.to_thread(client.execute_query, capped)
    except Exception as e:  # noqa: BLE001 - clean rejection, never 500
        # Detailed exception (may embed host/db/DSN) is logged APP-SIDE only; the
        # sandbox gets a generic string so no connection metadata ever leaks back.
        logger.info(
            "governed_broker audit deny token=%s user=%s org=%s ds=%s q=%s err=%s",
            token_id, user_id, org_id, ds_id, tqp.sql_hash(query), repr(e)[:200],
        )
        return {"ok": False, "error": "query failed"}

    # 4. Cap rows + bytes at the boundary; oversize → reject cleanly.
    try:
        raw, rows, truncated = tqp.frame_to_capped_parquet(df)
    except Exception as e:  # noqa: BLE001
        logger.info("governed_broker cap reject token=%s ds=%s err=%s",
                    token_id, ds_id, repr(e)[:200])
        return {"ok": False, "error": "result too large"}

    ms = round((time.monotonic() - t0) * 1000.0, 1)
    # 5. Structured audit — token id + query hash + shape only. NEVER creds/query text.
    logger.info(
        "governed_broker audit ok token=%s user=%s org=%s ds=%s q=%s rows=%d bytes=%d ms=%s trunc=%s",
        token_id, user_id, org_id, ds_id, tqp.sql_hash(query), rows, len(raw), ms, truncated,
    )
    return {
        "ok": True,
        "parquet_b64": base64.b64encode(raw).decode("ascii"),
        "rows": rows,
        "truncated": truncated,
    }
