# Power BI — Precompute, Train & DAX-Grounding Improvement Plan

**Status (2026-07-08):** P1 + P3 + P4 **BUILT + LIVE** (hot-cp + restart, NOT baked → reverts on `--force-recreate`; bake with v1.171.2). P0 + P2 found **already done**. P5 optional, P6/P7 deferred.

**Build outcome:**
- **P0 cache-enable** — NO-OP. `HYBRID_RESULT_CACHE` + `HYBRID_ANSWER_CACHE` default True, DB-backed, NOT in org overrides → already effective. Cover PBI (exact-repeat Q).
- **P2 measures+relationships** — ALREADY DONE. `HYBRID_BI_MODEL_INTROSPECT` (ON) wires `fetch_model_metadata` → `Connection.config['pbi_model_meta']` → `set_model_meta` → `_model_meta_prompt` → DAX system prompt. (Persist lives on Connection.config, not datasource_tables.)
- **P1 PBI column stats** — BUILT. `connector_sampler.py`: new `_column_stats_for_pbi` runs `EVALUATE COLUMNSTATISTICS()` per active table (fail-soft, 429-abort, PII-skip) → writes `metadata['cardinality'/'min'/'max']`. `tables_schema_section.py`: renders `distinct=`(distinct|cardinality) + `range="[min..max]"`; FIXED key mismatch (`values`↔`top_values`). Gated `LEARN_FROM_DATA`.
- **P3 semantic→DAX cell** — BUILT. `coder.generate_cell` gained `grounding: str = ""` param + labeled block; `create_data.py` passes `codegen_context.grounding_context` at BOTH cell call-sites (1787, 1813); `grounding.py` extended to emit `SemanticTable.description`+`use_cases` (was meanings-only). No-op when `CODER_GROUNDING` off / no approved semantics.
- **P4 unify train** — BUILT. `connector_auto_train.py`: new `_sample_values_and_stats` calls `sample_active_tables` ONCE per DS after the table loop in `run_autotrain_and_log` (both sync + Train button), fail-soft, gated `LEARN_FROM_DATA`, logs `stage="values"`.

**Verified:** all 6 files `py_compile` exit 0; container restart healthy; imports load; auth route 401 (serving). Backups `backend/.pbi_plan_backup/`. Rollback image `cityagent-analytics:pre-v1712`. Feature-level live proof (stats/grounding in an actual DAX prompt) pending a PBI train/sync + query on a signed-in per-user agent.

### Follow-on — Data Agent UI + 2 bug fixes (same day, BUILT + LIVE, not baked)

**UI (fe-sync, nuxt generate 0-err):**
- **Model left-nav tab** — new `Model` tab (`layouts/data.vue`) + `pages/agents/[id]/model.vue` showing Measures + Relationships from a new endpoint.
- **Tables stat columns** — `TablesSelector.vue` renders Distinct / Range[min..max] / Nulls% / Example chips (gated `show-stats`).
- **Per-step data drawers** — `AgentTrainingFlow.vue`: click any of the 9 training nodes → drawer with that stage's status + learned KPIs + its log lines (from existing sync-status, no new API).

**Backend:**
- **New endpoint** `GET /data_sources/{id}/model-meta` → `{measures:[{name,table,expression}], relationships:[{from_table,to_table,from_column,to_column,cardinality}]}`, fail-soft empty.
- **Bug: describe → 0 table descriptions** — table-desc gen was gated on non-empty columns; PBI tables with empty columns produced no description. Fixed with a name-only fallback (`autotrain/connector.py`).
- **Bug: introspect skipped → no `pbi_model_meta`** — the introspect block only ran on sync, and its gate skipped when tables lacked a datasetId. Fixed: extracted `persist_pbi_model_meta()` with a 3-tier datasetId fallback (table meta → client index → live dataset discovery), now called on **both** sync and the Train button.
- **★ Bonus bug: `get_schemas` dropped column metadata** — `TableColumn` was built without `metadata`/`description`, so ALL sampled values/stats were discarded before reaching the schema payload (P1 render depended on this). Fixed with a pass-through (`models/data_source.py`).

**Live-proven** (ds `325cee90`, Power BI · CRM2): `/model-meta` = 17 measures + 18 relationships; FE `/agents/{id}/model` = 200; `schema?with_stats` = 110 columns carry metadata. Table descriptions + cardinality/min/max fully populate on the **next Train**. Backups `backend/.pbi_ui_backup/` + `frontend/.pbi_ui_backup/`. Mockup `scratchpad/data_agent_training_mockup.html`.

---

## Original design below (P0-P7)

**Status:** DESIGN / PLAN ONLY — not built, not baked.
**Goal:** on connector-add + train, precompute more so later user analysis is **faster** (fewer probe queries, warm caches) and **more accurate** (DAX grounded on real stats + business meaning + measures).
**Scope:** Power BI / Fabric (DAX path) primary; most items connector-agnostic.

---

## Current state (verified this session)

| Capability | State |
|---|---|
| Table descriptions (LLM) → `SemanticTable` | ✅ persisted on train |
| Heuristic metrics (row_count, total_<col>) → `MetricDefinition` | ✅ but dumb (≤3 numeric cols, not LLM) |
| Example values/col → `columns[].metadata['values']` | ✅ but SEPARATE sampler (`connector_sampler`, flag `LEARN_FROM_DATA`), NOT in autotrain |
| Real table-name grounding (PBI HARD RULE) | ✅ `create_data.py:1503` |
| Column stats (COLUMNSTATISTICS) | ❌ **fetched then discarded** `powerbi_client.py:678` |
| Measure catalog (measures/relationships) | ⚠️ in-memory only, or only if SP=admin; NOT persisted by train |
| SemanticTable desc → DAX prompt | ❌ reaches planner only, NOT coder |
| SemanticColumn.meaning → DAX prompt | ⚠️ only monolith `generate_code`; PBI **cell path bypasses it** |
| `quality_notes` | ❌ stored, rendered nowhere (dead) |
| DAX result cache | ⚠️ `_dax_cache` in-process, 5-min TTL, per-worker, ephemeral |
| RESULT_CACHE / ANSWER_CACHE (source-agnostic) | ⚠️ exist, cover PBI, exact-question-keyed, OFF on live org |
| QUERY_CACHE | ⚠️ captures SQL text → PBI emits DAX → no PBI capture |
| AI relationship-inference (source-less data) | ❌ none |
| Precomputed rollups / materialized samples | ❌ none |

**Two disjoint train jobs today:** `connector_auto_train` (desc + heuristic metrics) and `connector_sampler` (example values) — different flags, not unified.

---

## Phases (each: backup + approval; branch flow feature/* → dev → staging → main)

### P0 — Free wins (flag flips, zero code)
- **Enable RESULT_CACHE + ANSWER_CACHE on org b2bec83d** via `hybrid_overrides`. Source-agnostic, already cover PBI. Repeat/near-repeat questions serve without LLM+DAX.
- Risk: exact-question-keyed → only helps repeats. Watermark invalidation already wired (row_count).
- Reversible: flip back.

### P1 — Keep the stats we already fetch (cheap, high value)
- **Stop discarding COLUMNSTATISTICS.** `powerbi_client.py:678` already has Min/Max/Cardinality/MaxLength → persist into `datasource_tables.columns[].metadata` (`cardinality`, `min`, `max`, `null_pct` where available).
- Feeds grounding → agent knows cardinality/range → fewer "let me probe" queries, better filters.
- ~1 file (client) + render in schema section.

### P2 — Persist the PBI model (measures + relationships)
- On train, call `INFO.VIEW.MEASURES()` + `INFO.VIEW.RELATIONSHIPS()` (already have `fetch_model_metadata`), **persist** to `datasource_tables.metadata_json['powerbi']` (measures with `expression`, relationship edges).
- Agent gets real measures + joins without per-session re-scan. Directly improves DAX (use existing measures, correct relationships).
- Render measures/relationships into `schemas_excerpt`.

### P3 — Semantic layer into DAX grounding (accuracy)
- **Fold `SemanticTable.description` + `SemanticColumn.meaning` into `schemas_excerpt`** in `create_data.py` next to PBI hard-rule block → hits BOTH cell + monolith, all connectors. (Cleanest; avoids threading `grounding_context` into `generate_cell`.)
- Optionally surface `use_cases`. Retire dead `quality_notes` or render it too.
- Business meaning disambiguates table/measure choice → better DAX.

### P4 — Unify train into ONE rich pass
- Merge `connector_sampler` (example values) INTO `connector_auto_train` so one Train action produces: desc + stats (P1) + example values + measures (P2) + meanings. Single flag, single job, single progress UI.
- Removes the two-disjoint-jobs foot-gun.

### P5 — Durable DAX result cache (speed)
- Replace/augment ephemeral in-process `_dax_cache` with a **durable, dataset-keyed** DAX result cache (key = dataset + normalized DAX + row-count watermark). Survives worker restart, shared across workers.
- Optional: capture DAX into a PBI equivalent of QUERY_CACHE (today SQL-only).

### P6 — Precompute common rollups (heaviest, optional)
- Warm-cache top-N frequent aggregates (totals by region/month/etc) on train or on schedule, via existing BI snapshot→DuckDB lane (`BI_SNAPSHOT`).
- Only if analysis latency still hurts after P0–P5. Real project, storage + refresh cost.

### P7 — AI relationship-inference for source-less data (optional, non-PBI)
- For raw SQL / uploaded files with NO defined FKs: LLM-infer joins + review-before-save + persist relationship objects (Wren "Generate relationships" parallel).
- **Skip for PBI/Fabric/modeled warehouses** (real relationships exist — P2 covers them). Build only if raw-source users hit wrong-join errors.

---

## Priority ranking (value ÷ cost)

1. **P0** — free, immediate (flag flip).
2. **P1** — cheap, we already fetch the data.
3. **P3** — cheap, lights up semantic layer for DAX.
4. **P2** — medium, real model knowledge.
5. **P4** — medium, hygiene/unification.
6. **P5** — medium-heavy, speed for repeat DAX.
7. **P6 / P7** — heavy / conditional. Only if measured need.

**Recommended first cut:** P0 + P1 + P3 (all cheap, cover speed + accuracy), then reassess.

---

## Landmines
- COLUMNSTATISTICS returns 0 rows silently on some datasets (v1.160.3 landmine) → guard, don't assume stats present.
- PBI live path = **cell** (`generate_cell`), which bypasses `grounding_context` → semantic layer MUST go via `schemas_excerpt`, not `grounding.py` (P3).
- `quality_notes` / `grain`: quality_notes stored-but-dead; `grain` column does NOT exist on SemanticTable.
- Example-values sampler + autotrain are DIFFERENT flags today (`LEARN_FROM_DATA` vs autotrain) — P4 unifies.
- RESULT_CACHE keyed on exact question text → novel phrasing misses (not a bug, a limit).
- Never put a real-looking table name in a codegen prompt EXAMPLE (weak models copy verbatim → phantom-table 404).
