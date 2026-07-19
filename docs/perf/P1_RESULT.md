# P1 — Planner Prompt Caching (Anthropic via OpenRouter) — RESULT

**Status:** P1a DONE + live-proven. Flag `HYBRID_PLANNER_CACHE` ON org b2bec83d.
Hot-cp deployed (reverts on force-recreate) → **bake pending** with later phases.

## Root cause found
Planner runs on `anthropic/claude-sonnet-4.6` via provider `custom` (OpenRouter) →
live client = `openai_client.OpenAi` (NOT `anthropic_client`). It built the system
prompt as a plain string with **no `cache_control`**. Anthropic models via OpenRouter
do NOT auto-cache → the full ~34k system prompt was re-billed every turn
(baseline planner `cache_read≈0` on sonnet vs ~130k on gemini, which caches implicitly).

## Fix (P1a — low risk, no prompt reorder)
`openai_client.inference_stream_v2`: for Anthropic model_ids, emit the system block as a
content-part list with `cache_control:{type:ephemeral}`. Gated `flags.PLANNER_CACHE`,
Anthropic-only, fail-soft (OFF or non-Anthropic → byte-identical plain-string).
+ new param `enable_cache=True`. Flag added 3-place in `hybrid_flags.py`.

Files: `app/ai/llm/clients/openai_client.py`, `app/settings/hybrid_flags.py`.

## Proof (report 71ce6d11, org b2bec83d, 2 turns)
```
planner turn-1 (cache WRITE): prompt 33,722 · cache_read 0
planner turn-2 (cache READ):  prompt 35,018 · cache_read 23,088   ← 68% cached
planner turn-2 (cache READ):  prompt 34,306 · cache_read 23,088
turn-1 wall 34.2s → turn-2 wall 12.9s
```
23,088 of ~34k planner tokens served from cache (~0.1x) on turn 2+.

## vs baseline (docs/perf/P0_BASELINE.md)
| metric | baseline | after P1a |
|--------|----------|-----------|
| planner cache_read (sonnet) | ~0 | 23,088 (68%) |
| turn wall (repeat) | ~27–34s | ~13s |

## Notes / limits
- Turn 1 pays the cache-WRITE premium (1.25x); net positive for any report ≥2 turns.
- Remaining ~11k uncached = the user-message context (schema/observations concatenated
  with the volatile question). Caching that needs **P1b**: reorder `_build_user_message`
  so stable context is a cacheable prefix. Deferred (medium risk, needs eval). 68% is
  already the bulk of the win.
- Non-Anthropic planners (gemini/deepseek/glm) unaffected — flag path is Anthropic-only.

## Rollback
Flag OFF (`HYBRID_PLANNER_CACHE=false` in org override) → plain-string system, byte-identical.
