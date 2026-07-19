# P6 — Notebook-kernel cells → terminal + self-heal — RESULT

**Status:** DONE + proven live. Hot-cp deployed on top of baked v1.179.0 → **bake
pending** (v1.180.0). Unlocks terminal routing for THIS org (which runs
`NOTEBOOK_KERNEL` → the cell path, which P4's monolith router didn't cover).

## What P6 does
Routes the Julius-style CELL path (`create_data` notebook-kernel branch) to the
Open Terminal sandbox for the upload-only lane (uploaded files, NO live clients →
credential-free). A drop-in for the in-process `NotebookKernel`. The existing
3-attempt self-heal loop (regenerate cell with `prior_error`) works unchanged.

## Design — filesystem-persisted namespace
The sandbox has no long-lived REPL, but its FS persists. NEW
`terminal_kernel.TerminalKernel` (drop-in: `run_cell(code) -> CellResult`,
`live_vars()`). Each cell is a self-contained program that:
1. unpickles the namespace from `_ns.pkl` (empty on first cell),
2. re-injects `pd`/`np` + the uploaded-file shim (`excel_files[i].path` → copied
   files) + `ds_clients={}`,
3. execs the cell (stdout captured),
4. recovers the result df (explicit `result`, else last new/changed non-empty df —
   mirrors `_recover_df_from_namespace`),
5. re-pickles picklable vars → `_ns.pkl` (so next cell sees them),
6. emits df (base64 parquet), stdout, a var summary (→ `live_vars`), or a traceback.

`run_cell` is SYNC (create_data calls it via `asyncio.to_thread`); it drives the
async terminal client with `asyncio.run` inside that worker thread. Never raises →
a transport error returns a CellResult with `.error` so the self-heal loop / caller
falls back.

## Wiring
`create_data.py` kernel branch: health-checked with `await` (the factory is sync),
then `_make_kernel()` returns `TerminalKernel` when `TERMINAL_EXEC` + `excel_files`
+ NO `ds_clients` + reachable; else the in-process `NotebookKernel`. Registry
caches per report. Fail-soft: unreachable/error → in-process, byte-identical.

## Files
- NEW `app/ai/code_execution/terminal_kernel.py`.
- `app/ai/tools/implementations/create_data.py` — kernel-factory branch.

## Proof
Standalone (live ca-terminal):
```
reachable: True
cell1 (load+aggregate, keep scalar `total`): result_var=result, 3 rows,
       live_vars=[df, total, result]
cell2 (use PERSISTED total + df): grand_total 254 (=100+50+24+80), nrows 4
       → namespace survived across cells (pickle) ✓
cell3 (bad column): CellResult.error = traceback  → self-heal input ✓
```
Live chat (org config: NOTEBOOK_KERNEL ON, upload CSV → analysis):
```
scopes: create_data.cell_gen ×3   ← kernel path
ca-terminal: POST /files/write + POST /execute + /status   ← cells ran in sandbox
```

## Credential invariant
Gated on `ds_clients` EMPTY (upload-only) → no DB creds enter the sandbox. Live
warehouse cells stay on the in-process fenced kernel (P5 will materialize warehouse
rows → parquet → terminal separately).

## Limits / follow-ups
- Cell functions/closures don't pickle → not carried between cells (rare in
  analysis cells; scalars/dfs/arrays do carry).
- Per-report workspace accumulates `_ns.pkl`/data → needs the P3 idle-TTL cleanup.
- `queries` always [] in the terminal kernel (upload-only has no SQL clients).
- Bake pending (v1.180.0) to make durable.

## Rollback
Flag `HYBRID_TERMINAL_EXEC` OFF → in-process NotebookKernel, byte-identical.
