# P0 — Performance Baseline (before Terminal/speed work)

Captured 2026-07-09 from `llm_usage_records`, real traffic last 4 days, clustered into
turns (new turn when inter-call gap > 60s) so per-stage deltas are single-turn clean.
Reproduce anytime with `docs/perf/stage_timing.sql`.

## Per-stage wall time (seconds)

| stage | n | avg_in tok | cache_read | avg_s | p95_s | notes |
|-------|---|-----------|-----------|-------|-------|-------|
| create_data.inspection | 4 | 5,903 | 0 | 30.9 | 42.5 | small n |
| create_artifact | 6 | 12,423 | 0 | 24.7 | 59.0 | pptx/artifact build |
| **create_data.code_gen** | 62 | 15,105 | 186 | **15.9** | **42.2** | monolith generate_df — heavy |
| **ambiguity_gate** | 45 | 558 | 0 | **8.6** | 31.2 | tiny prompt, still slow (queue/variance) |
| create_data.cell_gen | 73 | 6,071 | 0 | 8.4 | 26.5 | kernel path (smaller than code_gen) |
| **planner** | 370 | 28,346 | 1,712 | **8.1** | 21.0 | every turn · mostly UNCACHED (cache only gemini path) |
| create_data.viz_infer | 47 | 3,604 | 0 | 6.1 | 12.3 | |
| judge.response_quality | 107 | 2,118 | 0 | 5.6 | 15.7 | |
| **judge.instructions_context** | 156 | 6,426 | 0 | 5.1 | 9.5 | every turn |
| task_plan | 158 | 1,021 | 0 | 2.0 | 3.3 | fast |

## Typical SIMPLE-query turn (pre-flight committee, serial)

```
ambiguity_gate   ~8.6s   (flag-skippable)
task_plan        ~2.0s
judge.instr_ctx  ~5.1s   (sonnet; flash-lite path exists)
planner          ~8.1s   (28k tok, cache_read≈0)
                 ------
committee+plan   ~24s    ← matches observed 27s single-turn sample (5d16572a)
```
If an insight is built, add: `code_gen 15.9s` (or `cell_gen 8.4s` on kernel path)
+ `viz_infer 6.1s` + `judge.response 5.6s`.

## Where the time is (targets)

1. **Committee before planner = ~15.7s** (gate 8.6 + task_plan 2 + judge.instr 5.1).
   → **P2** skips gate+judge on simple, judge→flash-lite.
2. **planner 28k tok, cache_read≈0** = paying full every turn (gemini caches, sonnet doesn't).
   → **P1** prompt caching. Target 8.1s → ~3s.
3. **create_data.code_gen 15.9s / p95 42s** = monolith generate_df, regen-on-error.
   → **P4/P6** small cells in terminal, fix-one-cell.

## Baseline numbers to beat (golden targets)

| metric | baseline | target after P1+P2 |
|--------|----------|--------------------|
| LLM calls / simple turn | 4 | 1–2 |
| planner wall | 8.1s (p95 21s) | ~3s |
| committee wall | ~15.7s | ~2s (skipped) |
| simple-query total | ~24–27s | ~8–10s |
| planner cache_read | ~1.7k of 28k | ≈ full prefix cached |

## Method / caveat
Timestamps are record-INSERT time (written right after each call returns), so
delta = wall time of the NEXT stage. Cross-turn idle removed via 60s gap split.
Stages > 60s dropped as idle artifacts. Re-run `stage_timing.sql` after each phase
to prove the delta.
