# P4 — Route uploaded-file analysis → terminal — RESULT

**Status:** Code DONE + proven at the function/router level (3 paths). Full
chat→create_data live run pending the bake (app needs terminal-net + env active).
Flag `HYBRID_TERMINAL_EXEC` (default OFF). OFF or unreachable → in-process,
byte-identical.

## What P4 does
The upload-only lane — analysis touching ONLY uploaded files (no live DB/warehouse
client) is credential-free, so it runs in the isolated terminal sandbox instead of
the in-process ThreadPool. Crash/OOM there can't wound ca-app.

## Design — reuse the coder's output, reroute EXECUTION only
- Seam = `StreamingCodeExecutor.execute_code_async` (the chokepoint the streamer
  funnels through at code_execution.py:1967/2166). Codegen + all downstream
  (viz/step) unchanged — only the df-production reroutes.
- `_maybe_run_upload_in_terminal` gate (ALL required): `flags.TERMINAL_EXEC` +
  `excel_files` present + `ds_clients` empty + `input_df is None` +
  `"def generate_df" in code` + sandbox `health()` True. Any miss → None → the
  existing in-process path runs (byte-identical).
- `terminal_exec.run_uploaded_analysis`: copies each uploaded file into the
  per-user workspace (base64, binary-safe), writes the coder's `generate_df` + a
  harness that calls it with a shim `excel_files` (`.path` → copied files,
  `ds_clients={}`), runs it, ferries the result DataFrame back as base64 parquet
  between stdout sentinels (dtypes preserved). 24MB result cap → else fall back.

## Files
- NEW `app/ai/code_execution/terminal_exec.py` (helper).
- `app/ai/code_execution/code_execution.py` — module logger + `_maybe_run_upload_in_terminal` + branch at top of `execute_code_async`.
- Uses `terminal_client.py` (P3). Flag from P3 (`HYBRID_TERMINAL_EXEC`).

## Proof (against live cityagent-terminal:dev on ca-network, env-injected)
```
helper (real CSV → sandbox → generate_df groupby → df back):
  error None, rows 3, W=124 (=100+24), dtypes {region:object, revenue_usd:int64}  ← preserved

router execute_code_async:
  flag ON  + reachable   → TERMINAL   (httpx→ct:8000, "terminal upload analysis ok: 3 rows")
  flag ON  + unreachable → FALLBACK   ("...unreachable — stays in-process", correct df, no crash)
  flag OFF               → IN-PROCESS (no terminal calls, correct df)
```

## Credential invariant (held)
Only data files + the (credential-free) generated code enter the sandbox. This lane
is gated on `ds_clients` EMPTY, so no DB connection/token is ever in scope. The
warehouse lane (live clients) is untouched by P4 → stays on the fenced in-process
path (that's P5's job to materialize→terminal safely).

## Known limits / follow-ups
- Terminal-side code ERROR → currently falls back to in-process (re-runs, canonical
  error). P6 will instead feed the sandbox traceback straight into a cell self-heal
  retry (no double-run).
- Per-call uuid workspace → accumulates; needs the P3 idle-TTL cleanup job.
- Monolith `generate_df` shape only. Kernel/cell path (NOTEBOOK_KERNEL) not routed
  here — that's P6.
- LIVE chat run not yet done (needs bake to activate app↔terminal net/env).

## Rollback
Flag OFF → in-process path, byte-identical. Code is additive + fail-soft.
