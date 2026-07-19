"""Terminal query proxy — fenced warehouse SQL for the sandbox (HYBRID_TERMINAL_QUERY_PROXY).

P5 "hardened-A". Analysis code runs in the egress-locked Open Terminal sandbox
(credential-free), but a live-data query must still execute against the warehouse
WITHOUT the credentials ever entering the sandbox. This module is the app-side
security core that makes that safe:

    sandbox cell:  db_clients['name'].execute_query(sql)
                 → SHIM POSTs {token, client_key, sql} to the app listener
    app listener:  validate token → run through the EXISTING
                   QueryCapturingClientWrapper (AST read-only guard + per-user
                   row filter + capture) + physical read-only → parquet → back

What lives here (never in the sandbox):
  * Per-run CAPABILITY TOKEN — a short-lived HMAC-signed token (NOT credentials),
    Redis-backed so validation is multi-worker safe, scoped to {org_id, user_id,
    allowed client_keys}, TTL = run duration, rate-limited (max queries/run),
    revoked in the run's finally.
  * The run-client REGISTRY — process-local {token_id: {client_key: wrapped}},
    holding the SAME QueryCapturingClientWrapper objects the in-process cell path
    uses (reused, never a second executor), each additionally wrapped in a
    best-effort physical `SET TRANSACTION READ ONLY` barrier.
  * Result caps — a LIMIT is injected, rows + parquet bytes are capped at the
    boundary, oversize is rejected so the shim raises and the cell fails cleanly.
  * A structured AUDIT record per proxied query (never the token secret / creds).

Two independent write-barriers on every proxied query:
  (a) the sqlglot/regex AST guard `_enforce_readonly_query` inside
      QueryCapturingClientWrapper.execute_query (flags.READONLY_ENFORCE), and
  (b) a physical `SET TRANSACTION READ ONLY` for SQL/Postgres-style clients
      (capability-detected; fail-soft to guard-only for connectors that don't
      support a session read-only directive — see `_PHYSICAL_RO_TYPES`).

Row-level security cannot be skipped: the proxy calls the SAME
QueryCapturingClientWrapper, so `apply_row_filter` runs with the run's user
context (the wrapped clients were built for that user in construct_clients).

Blast radius: a sandbox escape that steals the token can do exactly what the
shim does — read-only, row-filtered, org+user-scoped, TTL-bounded, rate-limited
queries against that one user's own allowed connectors. It can read at most rows
the user could already see, and only until the run's finally revokes the token.

Everything is fail-soft. If Redis is not configured the token store degrades to
a process-local dict (single-worker correct); any error anywhere makes the
listener reject the query so the shim raises and create_data falls back to the
in-process fenced path, byte-identical.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ── tunables ────────────────────────────────────────────────────────────────
_DEFAULT_TTL_S = 600            # token lifetime (a generous run duration ceiling)
_DEFAULT_MAX_QUERIES = 200      # per-run query cap (rate limit)
_MAX_ROWS = 100_000             # hard row cap injected + enforced at the boundary
_MAX_PARQUET_BYTES = 24 * 1024 * 1024   # 24 MB parquet transfer ceiling

# Connector types that honour a session-level read-only directive → get the
# second (physical) write-barrier. Anything else is guard-only (documented).
_PHYSICAL_RO_TYPES = frozenset({
    "postgresql", "postgres", "redshift", "aws_redshift", "greenplum",
    "mysql", "mariadb",
})


# ── secret / signing ────────────────────────────────────────────────────────


def _secret() -> bytes:
    """HMAC signing key. Dedicated env wins, else the app's Fernet key, else a
    per-process ephemeral key (tokens still verify within one process)."""
    raw = (
        os.environ.get("TERMINAL_QUERY_PROXY_SECRET")
        or os.environ.get("DASH_ENCRYPTION_KEY")
        or ""
    )
    if raw:
        return raw.encode("utf-8")
    # No configured secret → stable-per-process fallback (never logged).
    global _EPHEMERAL_SECRET
    try:
        return _EPHEMERAL_SECRET
    except NameError:
        _EPHEMERAL_SECRET = uuid.uuid4().hex.encode("utf-8")
        return _EPHEMERAL_SECRET


def _sign(token_id: str) -> str:
    return hmac.new(_secret(), token_id.encode("utf-8"), hashlib.sha256).hexdigest()


def _make_token(token_id: str) -> str:
    return "%s.%s" % (token_id, _sign(token_id))


def _parse_token(token: Any) -> Optional[str]:
    """Return the token_id iff the HMAC signature verifies, else None."""
    if not isinstance(token, str) or "." not in token:
        return None
    token_id, _, sig = token.partition(".")
    if not token_id or not sig:
        return None
    expected = _sign(token_id)
    if not hmac.compare_digest(sig, expected):
        return None
    return token_id


# ── scope store: Redis-backed (multi-worker), fail-soft to in-process dict ───

_MEM_SCOPE: Dict[str, Dict[str, Any]] = {}   # token_id -> {scope, expiry, count}
_redis = None
_redis_init = False


def _redis_enabled() -> bool:
    return bool(os.environ.get("REDIS_URL"))


async def _get_redis():
    """Lazily connect to Redis (redis.asyncio). None → in-process fallback."""
    global _redis, _redis_init
    if _redis_init:
        return _redis
    _redis_init = True
    url = os.environ.get("REDIS_URL")
    if not url:
        _redis = None
        return None
    try:
        import redis.asyncio as aioredis
        _redis = aioredis.from_url(url, encoding="utf-8", decode_responses=True)
        logger.info("terminal_query_proxy: using Redis-backed token scope store")
    except Exception as e:  # noqa: BLE001
        logger.warning("terminal_query_proxy: Redis unavailable (%s); in-process store", e)
        _redis = None
    return _redis


def _scope_key(token_id: str) -> str:
    return "tqp:scope:%s" % token_id


def _count_key(token_id: str) -> str:
    return "tqp:count:%s" % token_id


def _mem_gc() -> None:
    now = time.time()
    for tid in [t for t, v in _MEM_SCOPE.items() if v.get("expiry", 0) <= now]:
        _MEM_SCOPE.pop(tid, None)


@dataclass
class RunToken:
    token_id: str
    token: str          # the signed string handed to the sandbox shim
    ttl_s: int
    max_queries: int


async def mint_run_token(
    *,
    org_id: Optional[str],
    user_id: Optional[str],
    allowed_client_keys: List[str],
    ttl_s: int = _DEFAULT_TTL_S,
    max_queries: int = _DEFAULT_MAX_QUERIES,
    extra_scope: Optional[Dict[str, Any]] = None,
) -> RunToken:
    """Mint a per-run capability token scoped to {org, user, allowed keys}.

    The scope lives in Redis (multi-worker safe) under a TTL = run duration, with
    a rate-limit counter. NOT credentials — only an HMAC-signed id + a scope
    record. ``extra_scope`` merges extra read-only fields into the stored scope
    (e.g. the governed-data broker stashes data_source_ids for reconstruction) —
    the reserved keys above always win. Never raises (falls back to in-process)."""
    token_id = uuid.uuid4().hex
    scope = dict(extra_scope or {})
    scope.update({
        "org_id": str(org_id) if org_id is not None else None,
        "user_id": str(user_id) if user_id is not None else None,
        "allowed": [str(k) for k in (allowed_client_keys or [])],
        "max_queries": int(max_queries),
    })
    ttl = int(ttl_s) if ttl_s and ttl_s > 0 else _DEFAULT_TTL_S
    try:
        client = await _get_redis()
        if client is not None:
            await client.set(_scope_key(token_id), json.dumps(scope), ex=ttl)
            await client.set(_count_key(token_id), "0", ex=ttl)
        else:
            _mem_gc()
            _MEM_SCOPE[token_id] = {"scope": scope, "expiry": time.time() + ttl, "count": 0}
    except Exception:  # noqa: BLE001 - fail-soft to in-process
        _MEM_SCOPE[token_id] = {"scope": scope, "expiry": time.time() + ttl, "count": 0}
    return RunToken(token_id=token_id, token=_make_token(token_id),
                    ttl_s=ttl, max_queries=int(max_queries))


async def revoke_run_token(token_id: Optional[str]) -> None:
    """Drop a token's scope + counter (call in the run's finally). Never raises."""
    if not token_id:
        return
    try:
        client = await _get_redis()
        if client is not None:
            await client.delete(_scope_key(token_id), _count_key(token_id))
    except Exception:  # noqa: BLE001
        pass
    _MEM_SCOPE.pop(str(token_id), None)


async def validate_and_count(token: Any, client_key: Any) -> Optional[Dict[str, Any]]:
    """Validate a proxied query: HMAC verify → Redis scope lookup → client_key in
    the allow-list → rate-limit increment. Returns the scope dict on success,
    None on ANY rejection (fail-closed). Never raises."""
    token_id = _parse_token(token)
    if token_id is None:
        return None
    ck = str(client_key or "")
    try:
        client = await _get_redis()
        if client is not None:
            raw = await client.get(_scope_key(token_id))
            if not raw:
                return None
            scope = json.loads(raw)
            if ck not in set(scope.get("allowed") or []):
                return None
            # Atomic rate-limit: INCR then compare.
            n = await client.incr(_count_key(token_id))
            if int(n) > int(scope.get("max_queries") or _DEFAULT_MAX_QUERIES):
                logger.info("terminal_query_proxy: token %s over query cap → deny", token_id)
                return None
            scope["_token_id"] = token_id
            return scope
        # in-process fallback
        _mem_gc()
        rec = _MEM_SCOPE.get(token_id)
        if rec is None or rec.get("expiry", 0) <= time.time():
            return None
        scope = rec["scope"]
        if ck not in set(scope.get("allowed") or []):
            return None
        rec["count"] = int(rec.get("count", 0)) + 1
        if rec["count"] > int(scope.get("max_queries") or _DEFAULT_MAX_QUERIES):
            return None
        scope = dict(scope)
        scope["_token_id"] = token_id
        return scope
    except Exception:  # noqa: BLE001 - fail-closed on any error
        return None


# ── run-client registry (process-local) ─────────────────────────────────────
# Holds the SAME wrapped clients the in-process cell path uses. Live DB clients
# can't be serialized to Redis, so this is per-process: the completion runs in
# ONE worker and registers there. If a proxied query lands on a DIFFERENT worker
# (multi-worker deploy, no sticky routing) the client won't be found → the
# listener rejects → the shim raises → create_data falls back in-process. So the
# proxy is correct under any worker count; it is most EFFICIENT with a single
# app worker (or sticky routing). Documented in P5_RESULT.md.
_RUN_CLIENTS: Dict[str, Dict[str, Any]] = {}


def register_run_clients(token_id: str, wrapped: Dict[str, Any]) -> None:
    _RUN_CLIENTS[str(token_id)] = dict(wrapped or {})


def unregister_run_clients(token_id: Optional[str]) -> None:
    if token_id:
        _RUN_CLIENTS.pop(str(token_id), None)


def get_run_client(token_id: str, client_key: str) -> Optional[Any]:
    return (_RUN_CLIENTS.get(str(token_id)) or {}).get(str(client_key))


# ── physical read-only barrier (2nd, independent) ───────────────────────────


def _conn_type(client: Any) -> str:
    spec = getattr(client, "_build_spec", None)
    if isinstance(spec, dict) and spec.get("type"):
        return str(spec["type"]).lower()
    for attr in ("connector_kind", "type", "source_type"):
        v = getattr(client, attr, None)
        if isinstance(v, str) and v.strip():
            return v.strip().lower()
    name = type(client).__name__.lower()
    return name[:-6] if name.endswith("client") else name


class _PhysicalReadOnlyClient:
    """Wrap a SQL client so each query first sets the session read-only.

    Best-effort second barrier, independent of the AST guard. For connectors that
    honour a session directive (`_PHYSICAL_RO_TYPES`) it issues `SET TRANSACTION
    READ ONLY` (`SET SESSION TRANSACTION READ ONLY` for MySQL/MariaDB) via the
    same client before the real query. Fail-soft: if the probe errors once, it
    marks itself guard-only and passes through thereafter. Connectors not in the
    set are guard-only by design. Delegates every other attribute to the original
    so the QueryCapturingClientWrapper still sees a normal client."""

    def __init__(self, original: Any) -> None:
        self._original = original
        ct = _conn_type(original)
        self.physical_readonly = ct in _PHYSICAL_RO_TYPES
        self._directive = (
            "SET SESSION TRANSACTION READ ONLY"
            if ct in ("mysql", "mariadb")
            else "SET TRANSACTION READ ONLY"
        )
        self._degraded = False  # flipped if the directive ever fails

    def execute_query(self, query, *args, **kwargs):
        if self.physical_readonly and not self._degraded:
            try:
                self._original.execute_query(self._directive)
            except Exception:  # noqa: BLE001 - degrade to guard-only, never block
                self._degraded = True
        return self._original.execute_query(query, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._original, name)


def build_proxy_clients(
    ds_clients: Dict[str, Any],
    *,
    organization_settings: Any = None,
    usage_context: Any = None,
    captured_queries: Optional[List[str]] = None,
    captured_timings: Optional[List[dict]] = None,
) -> Dict[str, Any]:
    """Build the run's wrapped clients for the proxy path.

    Reuses the ONE approved query path: a physical-read-only-capable SQL client is
    first given the best-effort physical barrier, then EVERY client is wrapped by
    `wrap_clients_for_capture` (AST read-only guard + per-user `apply_row_filter`
    + timeout + capture). No second query executor is created.

    Only physical-capable connectors (`_PHYSICAL_RO_TYPES`) get the inner wrapper;
    all others pass their ORIGINAL object through untouched so
    `QueryCapturingClientWrapper` sees the true class name — critical for row-level
    security, since `apply_row_filter` keys on the guarded client class
    (OpenProject/GLPI). Those connectors are not physical-RO types, so this keeps
    both barriers intact for every connector."""
    from app.ai.code_execution.code_execution import wrap_clients_for_capture
    physical: Dict[str, Any] = {}
    for key, client in (ds_clients or {}).items():
        if client is not None and hasattr(client, "execute_query") and \
                _conn_type(client) in _PHYSICAL_RO_TYPES:
            physical[key] = _PhysicalReadOnlyClient(client)
        else:
            physical[key] = client
    return wrap_clients_for_capture(
        physical,
        captured_queries if captured_queries is not None else [],
        captured_timings if captured_timings is not None else [],
        usage_context=usage_context,
        organization_settings=organization_settings,
    )


# ── result caps ─────────────────────────────────────────────────────────────


def cap_sql(sql: str, max_rows: int = _MAX_ROWS) -> str:
    """Inject a LIMIT ceiling if the SELECT has none, so the DB doesn't stream a
    huge scan. Fail-soft: on any parse issue return the SQL unchanged (the row +
    byte caps at the boundary still protect us)."""
    try:
        import sqlglot
        from sqlglot import expressions as exp
        tree = sqlglot.parse_one(sql, read="duckdb")
        if isinstance(tree, exp.Select) and tree.args.get("limit") is None:
            return tree.limit(max_rows).sql(dialect="duckdb")
        return sql
    except Exception:  # noqa: BLE001
        return sql


def frame_to_capped_parquet(df, *, max_rows: int = _MAX_ROWS,
                            max_bytes: int = _MAX_PARQUET_BYTES):
    """Serialize a DataFrame to parquet, capping rows then bytes.

    Returns (parquet_bytes, rows, truncated) or raises ValueError when the result
    exceeds `max_bytes` even after the row cap (the shim then raises → the cell
    fails cleanly → caller falls back)."""
    import io
    truncated = False
    if hasattr(df, "__len__") and len(df) > max_rows:
        df = df.head(max_rows)
        truncated = True
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    raw = buf.getvalue()
    if len(raw) > max_bytes:
        raise ValueError(
            "proxied result too large (%d bytes > %d cap); narrow the query / add LIMIT"
            % (len(raw), max_bytes)
        )
    return raw, int(len(df)), truncated


def sql_hash(sql: Any) -> str:
    return hashlib.sha256(str(sql or "").encode("utf-8")).hexdigest()[:16]
