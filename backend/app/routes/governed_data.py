"""Worker-independent governed-data listener (HYBRID_GOVERNED_DATA_TOOL).

Sibling of routes/terminal_proxy.py, with ONE difference that matters: this
endpoint reconstructs the fenced, RLS-wrapped client from the token's scope on
ANY worker (see governed_data_broker), so it is correct under `--workers N` with
no sticky routing — the multi-worker blocker that keeps the terminal proxy baked
dormant. The sandbox holds only a scoped, expiring HMAC capability token; creds
stay app-side.

Network assumption (same as terminal_proxy): only reachable from an internal,
no-egress network. It carries NO standard auth dependency because it must be
callable from the credential-free sandbox; it is useless without a valid, scoped,
unexpired, rate-limited token. Do NOT expose to public ingress.

Flag-gated: OFF → ok:false, nothing runs. Fail-closed on every error.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter
from pydantic import BaseModel

from app.ai.code_execution import governed_data_broker as broker
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/internal/governed", tags=["governed-data"])


class _GovernedQuery(BaseModel):
    token: str
    data_source_id: str
    query: str


@router.post("/query")
async def governed_query(body: _GovernedQuery):
    """Token-authenticated, worker-independent, fenced governed-data query.

    Returns {ok: true, parquet_b64, rows, truncated} or {ok: false, error}
    (always HTTP 200 so the sandbox shim reads the body and raises on ok:false)."""
    if not flags.GOVERNED_DATA_TOOL:
        return {"ok": False, "error": "governed data tool disabled"}
    return await broker.run_governed_query(body.token, body.data_source_id, body.query)
