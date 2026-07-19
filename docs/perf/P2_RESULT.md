# P2 — Fast path for agentic requests — RESULT

**Status:** DONE + live-proven. Flag `HYBRID_FAST_PATH` ON org b2bec83d.
Hot-cp deployed (reverts on force-recreate) → **bake pending** with P1.

## Finding that reshaped P2
Traced the "committee": of the pre-loop stages, only **ambiguity_gate is blocking**
(awaited pre-loop, ~8.6s / p95 31s). Both **judge scorings are `asyncio.create_task`**
(agent_v2.py 2968, 4485) = fire-and-forget, NOT on the critical path — skipping them
saves tokens/cost, not wall-time. task_plan is 2s (kept).

So P2 = skip the gate (+ the cost of the background judge) for **agentic/artifact**
requests where clarify never applies. Data questions keep the gate (clarify is real).

## Change
- `_looks_agentic(q)` (agent_v2.py): conservative verb×noun match (create/export/run
  × pptx/excel/dashboard/file…). Bare verb or bare noun alone does NOT qualify → a real
  data question ("what drove the drop in the report?") is never misclassified.
- Gate site: `if AMBIGUITY_GATE and not (FAST_PATH and _looks_agentic(q))`.
- Judge sites (early+late): `if not self._fast_path_agentic(): create_task(...)`.
- Flag `HYBRID_FAST_PATH` 3-place in hybrid_flags.py. Fail-soft: OFF → byte-identical.

Files: `app/ai/agent_v2.py`, `app/settings/hybrid_flags.py`.

## Unit check (detector)
```
create a pptx            -> True   (skip)
export this to excel     -> True   (skip)
what is revenue by region-> False  (keep gate)
show me the numbers      -> False  (keep gate)
```

## Live proof (org b2bec83d, FAST_PATH on)
| report | prompt | ambiguity_gate | judge.* | planner cache_read |
|--------|--------|----------------|---------|--------------------|
| p2-agentic | "Create a PowerPoint deck…" | ABSENT ✓ | ABSENT ✓ | 18,470 |
| p2-dataq2 | "how many members are there" | FIRED ✓ | — | 23,088 |

Agentic skips gate+judge; data question keeps the gate → quality preserved.
Data-Q turn wall **14.3s** (baseline 24–27s) — P1 caching carries most of that;
the agentic path additionally drops the ~8.6s gate + judge token cost.

## Notes / follow-ups
- The agentic test completion ran 180s+ — NOT the gate; that was the artifact BUILD
  (create_artifact + 3× cell_gen + 3× viz_infer + 5× planner). That codegen/artifact
  latency is P4/P6 territory (terminal + kernel), not P2.
- Data-question latency (gate still ~8.6s on the critical path) = the deferred
  "overlap the gate with context assembly" optimization (P2b, medium risk).

## Rollback
Flag OFF (`HYBRID_FAST_PATH=false`) → gate + judge fire exactly as today.
