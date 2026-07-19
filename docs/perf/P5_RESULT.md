# P5 — Terminal Query Proxy ("hardened-A")

**Flag:** `HYBRID_TERMINAL_QUERY_PROXY` (3-place, default **OFF**, per-org). Requires `HYBRID_TERMINAL_EXEC`.
**Status:** source-only. Not baked, not enabled, not committed. OFF ⇒ zero behaviour change.

## Problem

P4/P6 let analysis code run in the isolated Open Terminal sandbox, but only for the
**credential-free upload lane** (`_excel and not _ds_clients`). Anything that touches a
**live data client** stayed in-process because moving the client into the sandbox would
mean shipping warehouse credentials into a container we treat as potentially hostile.

P5 closes that: the *analysis code* runs in the sandbox, but the *warehouse SQL* executes
**fenced inside ca-app**. Credentials never leave the app.

## Flow

```
sandbox cell:   db_clients['name'].execute_query(sql)
             →  _ProxyClient shim POSTs {token, client_key, sql}
             →  http://app:3000/internal/terminal/query      (terminal-net only)
app listener:   validate token  (HMAC + Redis scope + client_key allow-list + rate-limit)
             →  look up the SAME wrapped client the in-process cell path uses
             →  physical SET TRANSACTION READ ONLY  (capability-detected)
             →  QueryCapturingClientWrapper.execute_query   (AST read-only guard
                                                             + apply_row_filter
                                                             + timeout + capture)
             →  cap rows + parquet bytes  →  parquet_b64  →  back to the shim  →  DataFrame
```

Creds stay in ca-app. The sandbox holds only a short-lived, read-only, row-filtered,
org+user-scoped **capability token** — revoked the instant the run ends.

## Files

| File | Purpose |
|------|---------|
| `backend/app/ai/code_execution/terminal_query_proxy.py` | **NEW.** Security core: HMAC token mint/validate/revoke (Redis-backed, fail-soft to in-proc dict), process-local run-client registry, `_PhysicalReadOnlyClient` (2nd write-barrier), `build_proxy_clients` (reuses `wrap_clients_for_capture`), `cap_sql` (LIMIT injection), `frame_to_capped_parquet` (row/byte caps), audit `sql_hash`. |
| `backend/app/routes/terminal_proxy.py` | **NEW.** The narrow listener: one route `POST /internal/terminal/query`. Token-auth only, fail-closed, always HTTP 200 (shim reads the body), structured audit log. |
| `backend/app/ai/code_execution/terminal_kernel.py` | Extended: `set_proxy_run(token,url,client_keys)` + `_proxy_setup_code()` injects the `db_clients` proxy shim into the per-cell harness. Upload-only lane unchanged. |
| `backend/app/ai/code_execution/terminal_client.py` | Added `cleanup_idle_workspaces(max_idle_minutes)` (idle-TTL workspace GC; scheduling note inline). |
| `backend/app/ai/tools/implementations/create_data.py` | Wires the proxy into the existing `NOTEBOOK_KERNEL` block: detect → build wrapped clients → mint+register token → run cells against the sandbox shim → revoke token in `finally`. Fail-soft to the in-process fenced path. |
| `backend/app/settings/hybrid_flags.py` | `HYBRID_TERMINAL_QUERY_PROXY` property + `UPGRADE_FLAGS` entry + `snapshot()` key. |
| `docker-compose.build.yaml` | `terminal` service: `/home` → **tmpfs** (RAM-only workspace; parquet never hits disk). |

## Reuse invariant

The proxy calls the **one approved query path** — `build_proxy_clients` runs
`wrap_clients_for_capture` to produce the exact `QueryCapturingClientWrapper` the
in-process kernel uses (`_enforce_readonly_query` + `apply_row_filter` + timeout +
capture). No second query executor exists. The only addition is an **inner**
`_PhysicalReadOnlyClient` layer, applied **only** to physical-RO-capable SQL
connectors (`postgresql/redshift/mysql/mariadb/…`), so guarded RLS connectors
(OpenProject/GLPI) keep their true class identity that `apply_row_filter` keys on.

## Self-audit — 10 issues → fix → residual risk

| # | Audited issue | How it's fixed | Residual risk |
|---|---------------|----------------|---------------|
| 1 | **Write path could bypass read-only** | Two independent barriers on every proxied query: (a) `_enforce_readonly_query` AST/sqlglot guard inside `QueryCapturingClientWrapper` (flag `READONLY_ENFORCE`, default ON); (b) physical `SET TRANSACTION READ ONLY` for `_PHYSICAL_RO_TYPES` (postgresql/redshift/greenplum/mysql/mariadb). | Physical barrier is **guard-only** for connectors that don't honour a session directive (BI/DuckDB/snapshot/bigquery/etc.) and best-effort for per-call-connection clients — documented in `_PHYSICAL_RO_TYPES`. Barrier (a) still applies to all. |
| 2 | **Credentials leaking into the sandbox** | The sandbox receives a **capability token**, never a connection string / OAuth token. All client construction + query execution happen in ca-app. | Token is embedded in the cell file in the (tmpfs) workspace; it is not a credential and is revoked at run end. |
| 3 | **Row-level security could be skipped** | Proxy runs the SAME `QueryCapturingClientWrapper`, so `apply_row_filter` (per-user, fail-closed) executes with the run's user context; the wrapped clients were built for that user in `construct_clients`. Physical wrapper deliberately skips guarded connectors so their class name still triggers the filter. Token is bound to `user_id`. | If a future physical-RO connector were also a guarded RLS connector the wrapper would mask it — currently disjoint; noted in `build_proxy_clients`. |
| 4 | **Network exposure of the listener** | Route does ONE thing (proxy a query) and carries no session auth — useless without a valid scoped token. Reachable only from the `terminal` container over `terminal-net` (`internal: true`, no host port, no egress). | Must NOT be added to the public ingress / reverse proxy. Documented in the route module + here. Defence-in-depth: token-auth means even accidental exposure is inert without a live token. |
| 4b/9 | **Per-run token, multi-worker safe, rate-limited** | Short-lived HMAC-signed token (`token_id.hmac`), scope in **Redis** (`tqp:scope:*`, TTL = run duration) so any worker validates it; rate-limit via atomic `INCR tqp:count:*` vs `max_queries` (200/run). Minted at run start, revoked in `finally`. Fail-soft to an in-process dict when `REDIS_URL` unset. | The live **wrapped client objects** can't be serialized to Redis → process-local registry. A query landing on a worker that didn't run the completion is rejected (→ shim raises → in-process fallback). Correct under any worker count; most efficient with 1 app worker or sticky routing. |
| 5 | **Blast radius of a sandbox escape** | Token is scoped to one `{org_id, user_id, allowed client_keys}`, every query is read-only + row-filtered, TTL-bounded, rate-limited, and revoked at run end. Workspace is per `(user, report)`. | An escape during the run can issue read-only, row-filtered, capped queries against that user's own connectors — i.e. rows the user could already see — until revocation. This is the accepted, minimal surface. |
| 6 | **Data residency (results on disk)** | `terminal` service `/home` mounted as **tmpfs** → the ferried parquet, staged files, and pickled namespace are RAM-only and vanish on stop. Plus `cleanup_idle_workspaces()` idle-TTL GC helper. | tmpfs consumes RAM (sized `TERMINAL_TMPFS_SIZE`, default 1g, inside the 2g `mem_limit`). Cleanup helper is **not yet scheduled** (scheduling note in the helper docstring); tmpfs reclaims all on restart regardless. Requires a compose recreate to take effect (can't hot-apply). |
| 7 | **Unbounded result size** | `cap_sql` injects a `LIMIT` (100k) when absent; `frame_to_capped_parquet` caps rows (100k) then rejects parquet > 24 MB; oversize → shim raises → cell fails cleanly (self-heal) or caller falls back. | A query returning ≤100k rows but a very wide/heavy 24 MB parquet is rejected rather than truncated silently (deliberate — fail loud). Caps are constants; tune in `terminal_query_proxy.py` if needed. |
| 8 | **No audit trail** | Every proxied query logs a structured line `{token_id, user_id, org_id, client_key, sql_hash, rows, bytes, ms, truncated}` on success, and a deny line on failure. Token secret, raw SQL, and creds are never logged (SQL is sha256-hashed, truncated). | Logs go to the app log stream; no dedicated audit sink/retention (reuses existing logging). |
| 10 | **No kill-switch** | `HYBRID_TERMINAL_QUERY_PROXY`, 3-place, default OFF, per-org via `hybrid_overrides`. OFF ⇒ the detection branch never imports/instantiates any proxy machinery; behaviour is byte-identical to the in-process fenced path. | Flag is read at run start; a mid-run flip doesn't affect an in-flight run (expected). |

## What the caller (you) must do to activate

1. **Recreate the stack** so the `terminal` service picks up the tmpfs mount (compose change can't hot-apply):
   `docker compose -f docker-compose.build.yaml up -d terminal` (or a full recreate after a bake).
2. **Enable the flags** for the target org (both required):
   `HYBRID_TERMINAL_EXEC` + `HYBRID_TERMINAL_QUERY_PROXY` = ON (Settings → Features, or `hybrid_overrides`).
   `HYBRID_NOTEBOOK_KERNEL` must also be ON (the proxy rides the notebook-kernel cell path).
3. **(Prod)** set `OPEN_TERMINAL_API_KEY` and optionally `TERMINAL_QUERY_PROXY_SECRET` (else the HMAC key
   falls back to `DASH_ENCRYPTION_KEY`), and `TERMINAL_QUERY_PROXY_URL` if the app service name ≠ `app`.
4. **Live test:** a live-client analysis question in a report with the flags on → confirm the sandbox
   shim POSTs to `/internal/terminal/query`, the audit line appears, rows come back, and pulling the
   terminal container / disabling the flag falls back cleanly to the in-process path (byte-identical).
5. **(Optional)** schedule `TerminalClient.cleanup_idle_workspaces` as a periodic sweep (see the helper
   docstring) if you don't rely on container-restart reclamation.

## Judgment calls needing review

- **Cross-worker execution.** Wrapped clients are process-local; a proxied query must hit the worker
  that ran the completion. Correct everywhere (falls back on a miss) but only *efficient* with a single
  app worker or sticky routing. If you run `--workers N` without stickiness, expect frequent fallback.
  Alternative (rebuild a client-in-worker from a serialized spec) was rejected per the "reuse, don't
  reconstruct" constraint.
- **Physical read-only coverage.** Only `_PHYSICAL_RO_TYPES` get barrier (b); everything else is
  guard-only (barrier (a)). Expand `_PHYSICAL_RO_TYPES` if you want physical enforcement on more
  connectors — verify each honours a session read-only directive first.
- **tmpfs sizing / RAM.** `/home` tmpfs draws on the 2g container `mem_limit`. Large upload-lane
  workspaces + result parquet share that budget; raise `TERMINAL_TMPFS_SIZE`/`TERMINAL_MEM_LIMIT`
  together if needed.
- **Token in the workspace file.** The capability token is written into `cell.py` in the tmpfs
  workspace. Acceptable (not a credential, revoked at run end) but noted for review.
