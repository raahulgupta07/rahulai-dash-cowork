"""Narrow query-proxy listener for the Open Terminal sandbox (HYBRID_TERMINAL_QUERY_PROXY).

ONE endpoint, one job: accept a proxied warehouse query from the sandbox shim,
authenticate it with a per-run capability TOKEN (not a session / not credentials),
run it through the app's existing fenced query path, and return parquet rows.

Network assumption (documented, enforced by compose): this endpoint is only
reachable from the `terminal` container over `terminal-net` (which is
`internal: true` — no host port, no egress). It carries NO standard auth
dependency because it must be callable from the credential-free sandbox; instead
it is useless without a valid, scoped, unexpired, rate-limited capability token.
A stolen token can only do what the shim can: read-only, row-filtered, org+user
-scoped queries against that one run's allowed connectors, until the run's finally
revokes it. Do NOT expose this route to the public ingress.

Fail-closed: any bad/absent/expired token, unknown client_key, over-rate, oversize
result, or execution error → a rejection the shim turns into a raise, so the cell
fails cleanly and create_data falls back to the in-process fenced path.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time

from fastapi import APIRouter
from pydantic import BaseModel

from app.ai.code_execution import terminal_query_proxy as tqp

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/internal/terminal", tags=["terminal-proxy"])


class _ProxyQuery(BaseModel):
    token: str
    client_key: str
    sql: str


@router.post("/query")
async def proxy_query(body: _ProxyQuery):
    """Execute a token-authenticated, fenced warehouse query for the sandbox shim.

    Returns {ok: true, parquet_b64, rows, truncated} on success, or
    {ok: false, error} on any rejection (always HTTP 200 so the shim reads the
    body; the shim raises on ok:false)."""
    t0 = time.monotonic()

    # 1. Authenticate: HMAC verify + Redis scope + client_key allow-list + rate-limit.
    scope = await tqp.validate_and_count(body.token, body.client_key)
    if scope is None:
        return {"ok": False, "error": "unauthorized or over-limit"}

    token_id = scope.get("_token_id") or ""
    org_id = scope.get("org_id")
    user_id = scope.get("user_id")

    # 2. Resolve the SAME wrapped client the in-process cell path uses. A miss
    #    (wrong worker / already revoked) → reject; the shim raises → fallback.
    client = tqp.get_run_client(token_id, body.client_key)
    if client is None:
        return {"ok": False, "error": "run client not available on this worker"}

    # 3. Cap + run through the fenced path (read-only guard + row filter + capture
    #    live inside client.execute_query). execute_query is sync → off the loop.
    capped_sql = tqp.cap_sql(body.sql)
    try:
        df = await asyncio.to_thread(client.execute_query, capped_sql)
    except Exception as e:  # noqa: BLE001 - surface a clean rejection, never 500
        logger.info(
            "terminal_query_proxy audit deny token=%s user=%s org=%s ck=%s sql=%s err=%s",
            token_id, user_id, org_id, body.client_key, tqp.sql_hash(body.sql), repr(e)[:200],
        )
        return {"ok": False, "error": "query failed: %s" % (str(e)[:300])}

    # 4. Cap rows + bytes at the boundary; oversize → reject cleanly.
    try:
        raw, rows, truncated = tqp.frame_to_capped_parquet(df)
    except Exception as e:  # noqa: BLE001 (ValueError oversize et al.)
        return {"ok": False, "error": str(e)[:300]}

    ms = round((time.monotonic() - t0) * 1000.0, 1)
    # 5. Structured audit — token id + sql hash + shape only. NEVER the token
    #    secret, the SQL text, or any credential.
    logger.info(
        "terminal_query_proxy audit ok token=%s user=%s org=%s ck=%s sql=%s rows=%d bytes=%d ms=%s trunc=%s",
        token_id, user_id, org_id, body.client_key, tqp.sql_hash(body.sql),
        rows, len(raw), ms, truncated,
    )
    return {
        "ok": True,
        "parquet_b64": base64.b64encode(raw).decode("ascii"),
        "rows": rows,
        "truncated": truncated,
    }
