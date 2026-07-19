# Agentic Merge — unified one-box Work Task pipeline

Goal: a non-technical user types ONE task; the durable Work Task runner
auto-configures everything (sources, table scope, approval leash, execution
lane) and surfaces the plan — no manual configuration.

All work is **additive + flag-gated, default OFF**. With every flag off, the
Work Task runtime is byte-identical to before. Enable per-org via
`organization_settings.config.hybrid_overrides` (loaded at boot → restart) or
Settings → Features. Every flag is in `UPGRADE_FLAGS` so it shows in the UI.

## Tracks & phases

| Phase | Flag | What it does | Module |
|-------|------|--------------|--------|
| P2 | `HYBRID_CANONICAL_ROLES` | Normalize sub-agent roles onto a stable taxonomy | `ai/runner/canonical_roles.py` |
| P3 | `HYBRID_TEAM_HANDOFF` | Dependent roles receive predecessors' outputs | `ai/runner/orchestrator.py` |
| P4 | `HYBRID_SOURCE_RESOLVER` | Enumerate the full source catalog (read-only lib) | `ai/runner/source_resolver.py` |
| P5 | `HYBRID_SOURCE_PICKER` | Auto-pick sources for a task that named none | `ai/runner/source_picker.py` |
| P6 | `HYBRID_AUTO_SCOPE` | Ground the task to the relevant table subset | `ai/runner/scope_resolver.py` |
| P7 | `HYBRID_AUTO_RUNTIME` | Relax read-only tasks from manual→auto approval | `ai/runner/runtime_router.py` |
| P8 | `HYBRID_AUTO_LANE` | Auto-pick native vs OpenHands lane | `ai/runner/lane_router.py` |
| P9 | `HYBRID_UNIFIED_SURFACE` | Emit ONE `runtime.autoplan` summary event | `routes/tasks.py` |

All wiring lands in `routes/tasks.py::_run_task`, between task-load and report
creation. Each hook is deterministic (no LLM), fail-soft, and short-circuits
when its flag is off.

## Dependencies

- P5 needs P4 (`_source_picker_on()` requires both `SOURCE_PICKER` and `SOURCE_RESOLVER`).
- P6 only runs once a task has sources (explicit or P5-picked).
- P8 only ever picks `openhands` when `HYBRID_OPENHANDS_LANE` is also on.
- P9 is a pure read-out over P5–P8; safe to enable last.

## Recommended enable order (per-org)

1. `HYBRID_SOURCE_RESOLVER` + `HYBRID_SOURCE_PICKER` — sources.
2. `HYBRID_AUTO_SCOPE` — scope.
3. `HYBRID_AUTO_RUNTIME` — approval leash.
4. `HYBRID_AUTO_LANE` (+ `HYBRID_OPENHANDS_LANE` if the sidecar is deployed).
5. `HYBRID_UNIFIED_SURFACE` — the one-box `runtime.autoplan` read-out.

Keep them **default OFF globally**; flip on per-org once proven for that tenant.
Do not force default-ON in `hybrid_flags.py` yet.

## Phase 10 hardening — ops knobs (env)

| Env | Default | Effect |
|-----|---------|--------|
| `WORKTASK_AUTO_MAX_SOURCES` | 5 | Cap on auto-picked sources per task. `0` disables P5. |
| `WORKTASK_AUTO_MAX_SCOPE_TABLES` | 12 | Cap on scoped tables per task. `0` disables P6. |

A failed auto-config telemetry write goes through `_safe_append` and never fails
the task it only describes. The pick/scope/classify helpers all fail-soft to a
safe default (pick→[], scope→[], autonomy→manual).

## Surfaced events (append-only log, `GET /api/tasks/{id}/events`)

- `sources.autopicked` `{data_source_ids}` — P5
- `sources.scoped` `{tables}` — P6
- `runtime.autonomy` `{autonomy}` — P7
- `runtime.autoplan` `{lane, autonomy, data_source_ids, scoped_tables, auto_configured}` — P9

## Verified (org b2bec83d, 2026-07-14)

Zero-config task `"Analyze music store album and artist sales trend"` →
auto-picked 2 sources, scoped to `[Artist, Album]`, relaxed autonomy to `auto`,
and emitted the consolidated `runtime.autoplan` — the whole pipeline from one
prompt with no manual configuration.
