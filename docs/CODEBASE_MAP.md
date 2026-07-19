# CODEBASE_MAP — CityAgent Analytics

> **Expert primer. Read this instead of scanning the tree.** Load-bearing 20% only: entry points,
> extension patterns, route mounts, top landmines. Auto-loaded via `@docs/CODEBASE_MAP.md` in CLAUDE.md.
> Companion: `CLAUDE.md` (rules/current state), `DEVLOG.md` (dated history), `ROADMAP.md` (forward plan),
> `docs/INGEST_BRAIN_DESIGN.md` (F09 universal-ingest design).
> **Keep current:** when a ship changes a load-bearing path/pattern, update this file (same habit as DEVLOG bump).
> Last verified: 2026-07-18 · `VERSION_HYBRID` **1.330.0** (BAKED `cityagent-analytics:dev`=`4d00c300443b` via `docker commit`, rollback `pre-upstream-465`, NOT git-committed) · mig head still **`worktask4`** — v1.330 used NO alembic migration (one MANUAL idempotent DDL: `ALTER TABLE llm_models ADD COLUMN IF NOT EXISTS context_window_override integer`).
> Newest bake (2026-07-18, v1.330 UPSTREAM 461→465 PORT, org b2bec83d, 6 new flags ON): **rolling compaction** NEW `app/ai/context/rolling_compact.py` (report-config-JSON `rolling_summary`, watermark 75% of `resolve_context_window`) hooked in `completion_service.py` STREAM path ~L2721 BEFORE lane forks + consumed in `message_context_builder.py` ~L1046 + SSE `context.compacted` (≠ old static `ai/context/compaction.py`/`HYBRID_CONTEXT_COMPACT`); **queue/steer** routes on `routes/completion.py` (`/reports/{id}/queued-prompts`, `/reports/{id}/steer`) + NEW `services/queue_steer.py` (Redis `steer:{completion_id}` GETDEL at agent_v2 ~L2929, queue pop at finalize ~L3640 w/ SET NX `qsweep:` claim) + SSE `queue.started`/`steer.ack`; **per-user memory** scope='user' on `ai/brain/agent_memory.py` (no DDL) + NEW tool `update_user_memory` + NEW `routes/user_memory.py` `/users/me/memories` + `<user_memory>` inject agent_v2 ~L2645; **instr quality** NEW `ai/tools/instruction_gate.py` + coverage-scored catalog in `instruction_context_builder.py` + NEW `read_instruction` tool (registry-gated `INSTR_CATALOG_TOOLS`); **clarify multi** `multi_select` (registry hook `apply_clarify_multi_select`); **repeat guard** agent_v2 ~L4093; **model ctx override** `llm_models.context_window_override` + `effective_context_window()`/`resolve_context_window()` (agent_v2 estimator + compaction + completion_service read it; catalog re-sync never writes it); **trace cost** `GET /console/reports/{id}/llm-usage`. ★Bulk docker-cp loop can silently miss a file (main.py did — routes 404 default "Not Found" capital-F = route absent vs flag-gate "Not found") → verify container CONTENT after bulk cp. Detail → memory `project_cityagent_upstream_461_465`.
> Newest bake (2026-07-14, v1.242→1.250 AGENTIC MERGE P2-P11, org b2bec83d, all 8 flags default OFF): one-box auto Work-task pipeline in `routes/tasks.py::_run_task` (between task-load and report-create) — P4 resolve→P5 pick→P6 scope→P7 autonomy→P8 lane→P9 surface. NEW pure `app/ai/runner/` libs: `source_resolver.py` (catalog), `source_picker.py` (auto-pick sources), `scope_resolver.py` (table scope→`[SCOPE]` prompt line), `runtime_router.py` (autonomy manual→auto), `lane_router.py` (native/openhands), `canonical_roles.py`+`orchestrator.py` edits (P2/P3 team). All deterministic/no-LLM/fail-soft; each short-circuits on its flag (`HYBRID_SOURCE_RESOLVER/SOURCE_PICKER/AUTO_SCOPE/AUTO_RUNTIME/AUTO_LANE/UNIFIED_SURFACE/CANONICAL_ROLES/TEAM_HANDOFF`). P10 caps env `WORKTASK_AUTO_MAX_SOURCES`/`_SCOPE_TABLES` + `_safe_append`. Events: `sources.autopicked/scoped`, `runtime.autonomy/autoplan` on `GET /api/tasks/{id}/events`. Tests `backend/tests/unit/test_agentic_merge_routers.py`. Detail → `docs/AGENTIC_MERGE.md` + memory `project_cityagent_cowork`.
> Newest bake (2026-07-13, v1.239 WORK TASK RUNTIME, org b2bec83d, flag `HYBRID_TASK_RUNTIME` default OFF): durable/resumable/event-sourced Cowork MVP. NEW `models/work_task.py` (`work_tasks` + append-only `work_task_events`, migs `worktask1`/`worktask2`) + `routes/tasks.py` (`POST /tasks`, `GET /tasks`, `GET /tasks/models` [DECLARE before `/{task_id}`], `GET /tasks/{id}`, `/events?after=`, `/outputs`, `POST /tasks/{id}/approvals/{confirmation_id}`; registered main.py). Runner `_run_task` = Redis `SET NX` claim-once → `ReportService.create_report` → **drives `CompletionService.create_completion_stream` from a bg task, mirrors SSE `resp.body_iterator`→event log** (REUSES real AgentV2, no new engine, OpenRouter only) → finalize reads last non-plan `CompletionBlock`. P4 approvals: autonomy→`report.approval_mode`, cowork gate (`agent_v2.py:3868`, flag `HYBRID_COWORK`) → `resolve_confirmation` cross-worker via Redis. P5 model picker (any OpenRouter incl Kimi K2; `_resolve_model_id` slug-or-rowid). P8 outputs (`ArtifactService.list_by_report`+`report_file_association`) + memory writeback (`agent_memory.write_memory` project scope). ★get_model_by_id=ROW-UUID; ★answer=CompletionBlock not completion.completion; ★SSE chunk-parse regex fallback for confirmation_id; ★bake=`docker commit` not build. Detail → memory `project_cityagent_cowork`.
> Prior verified: 2026-07-11 · `VERSION_HYBRID` **1.209.0** (rollback `pre-v209`) · mig head was single `trigger1` (chain `trigger1 → biuplift1 → sidesort1 → fileref1`).
> Newest bakes (2026-07-11, v1.196→1.209 whole stack, org b2bec83d): **v1.209 "Dashboard build stopped" FALSE-FAILURE fix** — `ArtifactFrame.vue` polled only `BUILD_TIMEOUT_MS=90000` (90s) then hard-failed + stopped polling → slow builds (minutes) completed but FE never picked up the `completed` artifact = false "build stopped". FIX: slowness≠failure — poll until explicit `status==='failed'` OR 15-min `HARD_TIMEOUT_MS` cap; transient fetch errors keep polling; `buildSlow` "Still building…" hint after 2min. Chat `reports/[id]/index.vue` `STREAM_WATCHDOG_MS` 150s→240s + RECOVER (reload completions on fire, no error if finished). LIVE-TESTED: build completed ~90s (exactly the old boundary), rich spec 13 widgets. **v1.208 ONE WORLD-CLASS DASHBOARD THEME** — migrated Tremor/shadcn/Geist grammar into native renderer: `DashboardSpecGrid.vue` `--ds-*` tokens on `:global(:root)` (canvas reads via getComputedStyle) + world-class `drawChart` (area fill/emphasized endpoint/rounded bars/value ticks/tabular-nums) + decision banner `.lvl-act|watch|hold`; backend `dashboard_spec.py` `_ACCENTS` = terracotta-led muted colourblind palette; `skills_library/dashboard-pro/SKILL.md` v2 = full design system (DB skill updated). **v1.207 DASHBOARD-AS-SPEC** — `dashboard_spec.py::build_rich_dashboard_spec` + `read_report_decision` (reuses `sense_maker.get_stored_sense_making`, no LLM); `create_artifact.py` gated `flags.DASHBOARD_PRO && mode=='page'` emits SSE `dashboard_spec`, keeps React blob fallback; composer overflow fix `MentionInput.vue`. **v1.206 Claude-chat** (`HYBRID_CLAUDE_CHAT`). **v1.204/1.205** progressive dashboard + Claude-narrative chat + dial removed. Flags DASHBOARD_PRO/DASHBOARD_SPEC/CLAUDE_CHAT/DEEP_ANALYSIS/WORKFORCE_TRUST ON b2bec83d. Detail → memory `project_cityagent_analytics_workforce`. ★slow-build ROOT still-open (secondary): backend `update_visualization_view failed: bar_chart.x/y required` retry loop + slow Auto model = the multi-min turns.
> Newest bake (2026-07-11): v1.196 SKILLS BUILD DOCUMENTS — file lane. `run_skill_file` gains `produces="data"|"files"`; "files" → NEW `ai/code_execution/terminal_skill_exec.py::run_file_skill` runs a python-pptx/openpyxl/docx script in `cityagent-terminal` (file I/O allowed, egress-locked) → base64 outputs out → persist `File`+`FileReference` → `/api/files/{id}/content` download. Anti-livelock per-turn cap `_bump_completion` (`SKILL_EXEC_MAX_PER_COMPLETION`=8) — `HYBRID_SKILL_EXEC` risky→experimental, ENABLED org b2bec83d. `markitdown[…]==0.1.6` in both requirements + `open-terminal/Dockerfile.cityagent` + `IMAGE_LIBS`. ★uvicorn worker cwd=`/app/backend`; `uploads/files/` is cwd-relative; ca-terminal egress-locked → sandbox pip ONLY at image build. Detail → DEVLOG 2026-07-11.
> Newest bakes (2026-07-10): v1.192/1.193 interactive dashboards (`frontend/public/libs/artifact-globals.js` — click-to-slice + chips + Explain-movers/drill) · v1.194 marketplace bulk import (`services/skills/universal_import.py::stage_all_skills_in_repo`, `POST /skills/import/bulk`) · v1.195 SkillOpt (`ai/skills/optimizer.py`, `POST /skills/{id}/optimize`+status+apply, flag `HYBRID_SKILL_OPTIMIZE` OFF). ★★★response-serializer emits LITERAL newlines in JSON — markdown-returning endpoints must `Response(content=raw_json_str)`.
> 2026-07-10 v1.189.4–1.191.0 SKILLS = INSTALL-FROM-ANYWHERE + DEFAULT LIBRARY + DASHBOARD-BUILD FIX (BAKED, org b2bec83d): (a) **Dashboard "build stopped" fix** — Explore artifacts `mode="explore"` 500'd the artifact API (`schemas/artifact_schema.py:26` Literal was page/slides only) → build task cancelled → stuck pending; widened Literal to include `explore`. (b) **Default skill library** — NEW `app/ai/skills/seed_defaults.py` (main.py boot, leader, idempotent, flag `HYBRID_DEFAULT_SKILLS`) seeds `skills_library/*/SKILL.md` global/active per-org; added 4 MiniMax doc skills + `reportlab`. (c) **Universal skill import** — NEW `app/services/skills/universal_import.py` (`stage_skill_source` github/url/archive adapters + `compat_check`, SSRF-guarded, 60-file/8MB caps) → reuses `ai/skills/importer.py::import_skill_folder`; routes `POST /api/skills/import[/preview]` (`routes/skill.py` ~373/445); flag `HYBRID_SKILL_UNIVERSAL_IMPORT`; FE `components/skill/InstallSkillModal.vue` (From-GitHub server full-folder + Upload-archive tab + compat badge). ★"From GitHub" WAS client-side browser-fetch (SKILL.md only). Detail → memory `project_cityagent_default_skills`.
> 2026-07-09 v1.179-1.182 OPENWEBUI-STYLE SPEED + OPEN TERMINAL SANDBOX (BAKED, org b2bec83d, all flag-gated default-OFF): P1 planner prompt-caching (`ai/llm/clients/openai_client.py` cache_control for Anthropic-via-OpenRouter, `HYBRID_PLANNER_CACHE`) + P2 agentic fast-path (`agent_v2.py::_looks_agentic`, `HYBRID_FAST_PATH`) + **NEW sandbox lane** `app/ai/code_execution/`: `terminal_client.py` (thin async REST to the vendored `open-terminal/Dockerfile.cityagent` → `cityagent-terminal:dev`, compose `terminal` svc on egress-locked `terminal-net`+`tmpfs /home`), `terminal_exec.py` (P4 upload monolith→sandbox), `terminal_kernel.py` (P6 `TerminalKernel` drop-in for `NotebookKernel`, pickled `_ns.pkl` cross-cell state, + P7 `arun_cell_stream` live streaming + `_Tee`/`@@LIVE@@`), `terminal_query_proxy.py` + `routes/terminal_proxy.py` (P5 HMAC-token fenced-warehouse proxy — creds stay in app, `POST /internal/terminal/query`). Flags `HYBRID_TERMINAL_EXEC`/`NOTEBOOK_KERNEL`/`TERMINAL_STREAM` ON; `TERMINAL_QUERY_PROXY` OFF (baked dormant — `_RUN_CLIENTS` process-local + `--workers 4`; enable single-worker/sticky). Wired in `tools/implementations/create_data.py` kernel factory. Detail → memory `project_cityagent_terminal_speed`.
> 2026-07-09 v1.176.0 UPSTREAM 0.0.435→441 PORT (source-only, all flag-gated default-OFF): NEW connectors **`servicenow`** (`data_sources/clients/servicenow_client.py`, live REST Table API, sys_dictionary/sys_db_object inheritance-aware schema, flag `HYBRID_SERVICENOW`) + **`opensearch`** (`opensearch_client.py`, query DSL / `_plugins/_sql`, flag `HYBRID_OPENSEARCH`) — both `requests`-only, registered via `client_path` in `data_source_registry.py`, schemas in `schemas/data_sources/configs.py`. **Oracle thick-mode + TCPS** (`oracledb_client.py` once-init `init_oracle_client`, env `ORACLE_THICK_MODE=0` forces thin; `OracleConfig.use_tcps`/`verify_ssl`; Instant Client 19c in `Dockerfile.base` — MIRROR into main `Dockerfile` inline base stage at bake). **Excel export + CSV BOM** (`routes/step.py` `?format=csv|xlsx` + `utf-8-sig` + RFC6266 `filename*`; `email_send_service.py`). **Triggers/Automations** flag `HYBRID_TRIGGERS`: `models/trigger.py` + mig `trigger1` + `routes/triggers.py` (owner CRUD + public `POST /api/ext/trigger/{id}` HMAC → spawn completion like telegram_webhook) + `main.py` include + FE `pages/automations/index.vue` + `useAppNav.ts` (Manage group). **Knowledge evidence** (`ai/brain/knowledge_proposer.py` `attach_evidence`/`read_evidence` sentinel on existing list JSON cols — NO migration; `routes/knowledge.py` `/pending` returns `evidence`; FE `components/knowledge/ReviewTab.vue`). **QVD progress** (`qvd_client.py` per-file size/rows/status/duration → `ConnectionIndexing.events_json`). **X MCP tile** (`frontend/components/MCPConnectionForm.vue` featured preset). Detail → `docs/UPSTREAM_GAP_PLAN.md`.
> 2026-07-08 v1.172.0 PBI PRECOMPUTE + DATA-AGENT UI + GREY-NODE FIX (BAKED, not pushed, org b2bec83d): (A) **Data Agent page = Nuxt route children** under `frontend/pages/agents/[id]/` w/ shared left-nav in `frontend/layouts/data.vue` (tab array `allTabs` ~:320 + `TAB_ICONS` ~:350 + `TAB_GROUPS` ~:416). NEW **Model tab** → `pages/agents/[id]/model.vue` (fetches new endpoint, shows measures+relationships). (B) NEW endpoint **`GET /data_sources/{id}/model-meta`** (`routes/data_source.py` ~:1292) reads PBI `Connection.config['pbi_model_meta']`→`{measures,relationships}`. (C) **Training strip** `frontend/components/agents/AgentTrainingFlow.vue` (9 nodes from `/data_sources/{id}/sync-status`) now colors by NEW payload key **`stage_details{<stage>:{status,count}}`** (`services/connector_sync.py`, read-time, additive) — status done/reused/empty/failed; reused=skipped-run BUT artifact exists (kills false-grey). (D) **Tables stats** `components/datasources/TablesSelector.vue` renders Distinct/Range/Nulls/Examples from `columns[].metadata` when `:show-stats` (schema `?with_stats=true`). (E) LANDMINE FIXED: `models/data_source.py get_schemas` built `TableColumn(name,dtype)` WITHOUT `metadata`→ALL sampler stats/values silently dropped before schema payload; now pass-through. (F) LANDMINE: table descriptions stuck 0 → `ai/brain/knowledge_proposer._propose_semantic_table` refused to write a blank-but-approved row; now backfills. (G) PBI train grounding: `connector_sampler._column_stats_for_pbi` (COLUMNSTATISTICS→metadata), `coder.generate_cell` +grounding param, `connector_auto_train` `_sample_values_and_stats`+`persist_pbi_model_meta` on Train path. ★only_new dedup lives in `autotrain/connector.py` `autotrain_data_source` — NOT used by prod `run_autotrain_and_log` (calls `autotrain_connector` per-table directly). Detail → memory `project_cityagent_pbi_precompute_plan`.
> 2026-07-05 v1.113 SPLIT JOINT MS CONNECTOR (committed `0f0761d6`, org b2bec83d): Power BI + Microsoft Fabric are now TWO separate cards on `/agents` (connect Fabric→Fabric agent, connect PowerBI→PowerBI agent, no fan-out/dupes). The joint "Microsoft (Fabric + Power BI)" tile was flag-gated (`HYBRID_MS_UNIFIED_SIGNIN`) NOT hardcoded — ONE change: `frontend/components/connectors/ConnectorsMsHub.vue` `catalog` computed = `baseCatalog` always (dropped `combinedTile`/`unifiedEnabled` + `unified`/`fanout` in `startConnect`/`onRegistered`). Flag `superseded_by HYBRID_PER_USER_CONNECTOR` (inert/Legacy). Backend already made separate agents per template `type` (`ms_fabric` vs `powerbi_user`); `per_user_connector._build_fabric_sibling` only fires on `fanout=true` (only from the old combined tile). Existing connected agents untouched.
> 2026-07-05 v1.105 SELF-HEALING INGEST (BAKED, not committed, org b2bec83d): kills the recurring "only April" partial
> ingest for ANY dataset. 4 flags (`hybrid_flags.py`): `HYBRID_ONE_TABLE_MERGE`+`HYBRID_INGEST_RECONCILE` flipped ON,
> NEW `HYBRID_INGEST_SELFHEAL`+`HYBRID_AUTOEDA_AUTOAPPROVE` (default ON). P1 cross-session merge — `_try_merge_same_schema`
> (`routes/data_source_from_file.py`) matches by TOLERANT column-signature (`_same_template`, ±10% drift) + prefers the
> studio's bound source (new `studio_id` on from-file req); `spreadsheet_client._load_frames` groups same-template→ONE
> table + `_source_period`. P2 fail-loud — `services/ingest/reconcile.py` flips source DEGRADED on shortfall + injects
> "do NOT fabricate missing periods" (`tables_schema_section._render_coverage_note`). P3 self-heal — NEW
> `services/ingest/selfheal.py::selfheal_data_source` (find unclaimed same-sig orphan staging tables → backup →
> idempotent `INSERT…SELECT…WHERE NOT EXISTS` on `_row_key`/`_content_hash`); wired train Stage 0b
> (`train_orchestrator.py`) + `POST /api/data_sources/{id}/repair` (`data_source.py`) + "Repair data" btn
> (`StudioAutopilotV2.vue`). P4 — `ai/knowledge/docs_index.py::ingest_doc` `_resolve_ingest_status` first-party
> (`source='upload'`) → approved; learned proposals keep review gate. v1.104 no-dup-agents: `connector_kind` on DS list
> (`services/data_source_service.py`) + `/agents` `allAgents` filter = connectors-only; create-agent-first
> (`pages/agents/new`). v1.103: metrics UnboundLocalError fix (`routes/intelligence.py`), merged Insights&Forecasts tab,
> dashboard/slides Generate→chat. Detail → CLAUDE.md "Current state".
> 2026-07-05 TIMELESS NAMING + DOC→KNOWLEDGE (BAKED, not committed, org b2bec83d): (1) **timeless table
> names** — `data_sources/clients/spreadsheet_client.py::_load_frames` now strips the month/year token at
> table CREATION (new `_timeless_name` = slug→`post_ingest.derive_period_and_stem`; `_canon` slug-before-strip),
> gated `ONE_TABLE_MERGE`. `jan_25`/`aug_25`/`2025_08`→`…_mm_conso_data_report` (Aug-proof; kills the old
> `_apr_25` misnomer). Agents re-derive names LIVE → existing agents self-heal. (2) **any-type doc→Knowledge** —
> NEW `services/knowledge/file_ingest.py` (`ingest_file_to_knowledge`/`backfill_data_source_docs`): extract text
> from any attached doc (pdf/docx/pptx via ingest_brain extractors, xlsx digest, txt/md/html/json) →
> `ai/knowledge/docs_index.ingest_doc` → KnowledgeDoc+chunks, approved+idempotent. Flag `HYBRID_DOC_KNOWLEDGE`
> (default ON). Hooks: `services/file_service.upload_file` (on attach) + `train_orchestrator` `ingest_docs` stage
> (before hybrid_index). Detail → memory project_cityagent_timeless_naming_doc_knowledge.
> 2026-07-04 UPSTREAM PORT WAVE 3 (RBAC depth, BAKED+committed, flag-OFF default): #489 conn-grants ·
> #488 USD-quota(mig usdquota1) · auto-publish · #467 standalone-connectors · #497 file-refs(mig fileref1,
> context-builder inject) · #487 MCP-gateway(on routes/mcp.py). + DEFAULT-ENABLE PASS: 60 safe flags ON via
> DB override org b2bec83d (128/137 ON), 7 held (dep/cost), 7 env-only tagged status="risky". Detail →
> memory project_cityagent_upstream_port + CLAUDE.md "Current state". LANDMINE: hybrid-flags API JSON has
> control chars → parse strict=False; parallel pods must use TARGETED git add (not -A) to avoid commit-sweep race.
> 2026-07-03 PRE-PROD HARDENING (source-only, NOT baked — see CLAUDE.md "Current state"): 11 fixes
> incl multi-worker Redis state, per-org flag ContextVar (`OrgFlagContextMiddleware`), console cross-org
> leak, Fernet prod-boot guard, sandbox `__builtins__`+SyntaxError, `READONLY_ENFORCE` default-ON,
> MCP/git/SSRF/WS auth, evaluator fail-closed, RESULT_CACHE→live create_data. LANDMINE: env change needs
> recreate → BAKE FIRST or hot-cp fixes are wiped.
> v1.76.0: **learn-from-data** — kills connector domain hallucination. A per-user PBI connector named
> after its sign-in method ("Power BI (User Sign-in)") + a name-only schema (PBI has no FKs) made the
> onboarding generators invent a fake domain (@SignInLogs). Fix1 (always-on, `ai/agents/data_source/data_source.py`):
> `_clean_ds_name` strips auth framing, `_grounding_block`+`_table_allowlist` inject "ignore the name for
> domain; reference ONLY these real tables; never invent" into all 4 generators. Fix2 (flag
> `HYBRID_LEARN_FROM_DATA`, new `services/connector_sampler.py`): sample `EVALUATE TOPN(8)` per active
> table → example values into `DataSourceTable.columns[].metadata['values']` (schema renderer already
> surfaces `values="…"`); PII col-names never sampled; wired `per_user_connector.sync_clone_bg` 4b-2.
> LANDMINES: PBI TOPN df cols come as `Table[col` (pandas drops `]`) → `_strip_bracket` handles both;
> flag DB override MUST use ENV-key `HYBRID_LEARN_FROM_DATA` (`load_overrides_from_db` only honours
> `UPGRADE_FLAGS` keys); `llm_sync` audit_log needs a real attached User (None → FK rollback of the learn).
> Rollback tag `pre-learn-from-data`. Detail → memory `project_cityagent_table_relevance`.
> v1.74.2: 3 bug fixes (baked, NOT pushed) — (1) per-user connector connect 500: `per_user_connector.connect()` fed an
> EXPIRED request-session `organization` into `create_connection`; sync `organization.id` → AsyncSession lazy-load →
> MissingGreenlet. Fix = `_register_clone_fresh_session()` (fresh `async_session_maker` + `expunge()` force-loaded
> org/user → detached+populated, no lazy-load) + blocking MS `requests` offloaded via `asyncio.to_thread`.
> (2) query crash on every chat: `ai/agents/planner/prompt_builder_v3.py` f-string had unescaped literal JSON braces in
> the clarify examples (`{"text":…}`) → `Invalid format specifier`. Fix = double the braces. LANDMINE: any prompt
> f-string with literal JSON MUST use `{{ }}`. (3) removed duplicate `/connectors/available` page (nav item +
> `pages/connectors/available.vue`); the `/connectors/available` API endpoint STAYS (Data Agents hub reads it).
> v1.73.0: live in-agent sync log — connector clone build moved to BG task `per_user_connector.sync_clone_bg`
> (after `register_template_for_user(defer_sync=True)` returns shell); DB-backed `ConnectorSyncRun` (mig `connsyncrun1`,
> `services/connector_sync.py`); route `GET /data_sources/{id}/sync-status`; FE `components/agents/AgentSyncLog.vue`
> CLI terminal on agent Overview. LANDMINE: alembic dir = `backend/alembic/` (NOT `backend/app/alembic/`); DB-backed
> because in-mem breaks across `--workers 4`.
> v1.72.0–1.72.2: adaptive connector sign-in — `powerbi_device_code.ropc_token` (email+pw, AADSTS MFA-codes→device
> fallback) + `per_user_connector.connect()` + route `POST /connectors/{id}/connect`; FE `ConnectorsRegisterModal.vue`
> (email+pw→device-code fallback + step-checklist progress), wired into `ConnectorsMsHub.vue` tiles. Flag `HYBRID_ADAPTIVE_CONNECT`.
> v1.69.1–5: PowerBI (User Sign-in) LIVE in hub (`powerbi_user`); admin no-typed-DB (`MSFabricConfig.database`
> optional + `MsFabricClient._accessible_databases`/`_get_tables_for_db`, NEEDS-LIVE-TEST); COMPACT tiles + ⚙gear;
> Connections chips REMOVED; NEW `pages/connectors/manage.vue`. LANDMINES: private (owner_user_id) conns must skip
> the CONNECTOR_AS_AGENT hook (`if not owner_user_id:` in create_connection — else dupe+public-leak);
> `_resolve_client_by_type`→`resolve_client_class` (client_path, not name-derive); per-user connect
> `create_connection(validate=False)` (empty PowerBI catalog must not hard-fail).
> v1.69.0: **MS Connectors Hub on `/agents`** (BAKED, rollback `pre-connector-hub-revamp`) — admin configs a
> Fabric TEMPLATE once (`is_user_template=True` DataSource + `auth_policy=user_required` Connection), each user
> signs in via **device-code** (FOCI `1950a258…`, no app-reg) → private per-user clone syncs under their token.
> `powerbi_device_code.py` scope-parametric + `refresh_to_access_token()`; `MsFabricClient(refresh_token=)` mints
> Fabric SQL token→ODBC `attrs_before={1256}`. Routes **`/api/connectors/*`** (`device-code/{start,poll}` +
> `available` + `register`; router NO prefix, main.py adds `/api`). FE `components/connectors/ConnectorsMsHub.vue`
> (explicit import) top of `pages/agents/index.vue`. Flag `HYBRID_PER_USER_CONNECTOR`. Detail → memory
> `project_cityagent_ms_connector_hub`.
> v1.67.0: **Data Agents page** (bagofwords parity) — `/agents` (DataSource=agent: list/create/connection/tables/
> context/tools/queries/evals/monitoring) surfaced in TOP nav between Studios & Workspace (`useAppNav.ts` `direct:'/agents'`,
> top-bar-only). `services/connector_agent.py` reworked: connector-connect → DataSource `is_public=True` (flag
> `HYBRID_CONNECTOR_AS_AGENT`, Studio path REMOVED). `is_public` (see agent, `get_data_sources:983`) + `user_required`
> (own login) = admin connects once → whole org chats, each as self. Supersedes v1.66 Studio.
> v1.66.0: **Connector → Data Agent** (flag `HYBRID_CONNECTOR_AS_AGENT`) — on connection-create,
> `services/connector_agent.py::auto_create_agent_for_connection` auto-spawns an org-shared Studio
> bound to the connection (idempotent via `Studio.config.source_connection_id`, greenlet-safe, fail-soft;
> hooked in `connection_service.create_connection`). Power BI `tenant_id` moved to `PowerbiUserConfig`
> (admin sets once), optional in creds; `construct_client(s)` strip None-from-creds pre-merge so a blank
> per-user field can't wipe the admin tenant. Phases 3-5 = reuse (org-list, `ReportAgentPanel` sign-in
> gate, per-user `resolve_credentials`). Flag ON org 7d372305.
> v1.65.0: Power BI P3 device-code sign-in (MFA-safe, BAKED) — `services/powerbi_device_code.py` (start/poll,
> offline_access→refresh_token), routes `POST /data_sources/{id}/my-credentials/device-code/{start,poll}`
> (poll-success persists Fernet refresh_token), `PowerBIUserClient.refresh_token` + refresh-grant in `connect()`,
> FE "Sign in with a code" button. Flag `POWERBI_USER`. Tester `scratchpad/pbi_devicecode_app.py` (:8901).
> v1.64.0: Power BI per-user connector next phase (BAKED) — `services/powerbi_multi_tenant_scan.py::scan_all_tenants`
> (loop `get_schemas()` per discovered tenant → merged tenant-tagged overlay), P5 storage-mode gate + P4 brute
> table-discovery in `powerbi_client.py` (`_is_dataset_queryable`, `_brute_discover_tables`; hardened skip-empty-DB +
> abort-on-429). Route `POST /data_sources/{id}/my-credentials/scan-all-tenants`. Flag `POWERBI_USER` ON org 7d372305.
> v1.63.0: verified-golden EVAL GATE wired into `ai/knowledge/train_orchestrator.run_training` (stage after
> `joins`, before `hybrid_index`; gated `HYBRID_VERIFIED_GOLDENS`+`HYBRID_FULL_PIPELINE`) — loads
> `AgentDefinition`s → `services/train/golden_gen`→`eval_gate` → saves matches via `routes/pipeline._save_golden`,
> HOLDS mismatch. See `docs/TRAINING_TODO.md` + `TRAINING_STATE.md`. Offline flag-test LANDMINE: bare
> `docker exec python` skips `load_overrides_from_db` (flags read OFF) — `set_override`/load first.

## Report agent binding — INVARIANT (v1.134, do not re-split)
A report's agent binding = exactly ONE of `{auto}` / `{studio:S}` / `{agent:A}`, held in `studio_id` + `data_sources`.
- **FE writes it through ONE function only:** `DataSourceSelector.setReportBinding({studioId, agentIds})` → single `PUT /reports/{id}` that ALWAYS sends BOTH `studio_id` (real id OR explicit `null`) and `data_sources`. NEVER write only one field, and NEVER add a second persist path (that reopens the whole "shows X but queries Y / can't unset studio" bug class). Auto→`null,[]` · Studio→`id,members(/studios/{id}/sources)` · Agent→`null,[agent]`.
- **Backend is the single authority for display:** `report_service.get_report` → `_effective_data_sources` returns the STUDIO's members when `studio_id` set, else the report's own `data_sources`. Working Folder + grounding read this — they can't diverge from what the report queries. `update_report` uses `exclude_unset` so a literal `studio_id:null` CLEARS the studio.
- **One report per create:** `PromptBoxV2.createReport` sends ONE binding field (studio_id XOR data_sources) + `isCreatingReport` in-flight guard (was POSTing both → backend made two reports).
- Picker seed-once/pick-wins: `_seededReportKey` + `_userPicked` (never revert a live pick). onAgentPickerChange dedupe: `_lastPickerIds`.

## v1.41.0 live training log (CLI) + AI column meanings + SOON cards
- **Train log:** `ai/knowledge/train_orchestrator.py` keeps a capped timestamped `log[]` in `_train_status`. A
  per-run `_RunLogHandler` (attached to loggers `app.ai.knowledge`/`app.ai.llm`/self, detached in `finally`)
  captures the trainer + LLM-client lines (model/tokens/counts); plus explicit `_log()` markers (`▸ <stage>`,
  default-model, done/failed). `_LOG_CAP=400` in-proc, `_LOG_PERSIST_CAP=200` mirrored to DB. New
  `reset_status()` + `POST /studios/{id}/train/reset` (clears a stuck `running` status). FE
  `pages/studios/[id]/index.vue`: inline panel under the "3 · TRAIN" card — Logs⇄Steps toggle, warm-dark
  `#1b1813` terminal (mono, auto-scroll, level colors), %-bar, Reset/Retry, on-mount `loadTrainStatus()`.
- **AI column meanings (closed a real gap):** NOTHING auto-wrote `SemanticColumn.meaning` before (manual PATCH
  only — `knowledge.py:165` seeds `meaning=""`). New `propose_column_meanings(db,*,organization,data_source,
  model,llm_inference=None)` + `build_column_meaning_prompt()` in `ai/brain/knowledge_proposer.py` (LLM → blank,
  non-approved columns → `status='pending'`, never overwrites approved, returns `{"columns":[ids]}`, fail-soft).
  Route `POST /api/knowledge/ai-suggest-columns/{ds}` (gated `SEMANTIC_LAYER`, placed BEFORE the `/{kind}/{id}`
  catch-all). Folded into the Auto-train `semantic_metrics` stage (per-source, auto-approved like sem/met;
  detail → `N col meanings`). FE `components/knowledge/SemanticTab.vue` "Suggest column meanings" button.
- **Cards:** `reports/[id]/index.vue` Infographic + Insight Map → dimmed `SOON` non-clickable (Excel stays live).
- LANDMINE: column meanings still need APPROVAL to inject (review gate). Standalone route writes pending;
  Auto-train auto-approves. LANDMINE: a fresh/new org has ZERO `hybrid_overrides` → all Intelligence tabs show
  "Enable…" placeholders; set `organization_settings.config.hybrid_overrides` + restart (boot loads them).

## v1.38–1.39 one-click artifacts (HYBRID_ONECLICK_ARTIFACTS — was HYBRID_SLIDE_DECK)
`routes/report_slides.py` turns the empty Dashboard/Slides/Excel right-panel views into one-click builders, no chat.
- `POST /api/reports/{id}/dashboard/generate` (mode='page') + `…/slides/generate` (mode='slides') → shared
  `_generate_artifact(mode)`: resolves org default LLM, runs `CreateArtifactTool` with a MINIMAL hand-built
  `runtime_ctx` (db/report/user/org/model; context_hub/view/head_completion=None, all guarded), reuses the chat
  pipeline (page→React dashboard; slides→python-pptx → `PptxCodeExecutor` → preview PNGs). Deletes its own
  `status='failed'` artifact so it can't flip hasPageArtifact/hasSlidesArtifact with an empty frame.
- `GET /api/reports/{id}/workbook` (read-only, NO LLM) → `{sheets:[{name,columns,rows}]}`, one per query's latest
  success step (`steps.data` parquet-hydrated, cap 5000×50). The `/api/queries` LIST strips step rows, so the Excel
  tab can't build client-side — this feeds it.
- FE `pages/reports/[id]/index.vue`: dashboard CTA branch before page `ArtifactFrame` + slides CTA in the slides
  fallback (both gated `oneClickEnabled` = `/organization/hybrid-flags` `HYBRID_ONECLICK_ARTIFACTS.effective`);
  `excelSheets` prefers `serverSheets` (fetched `/workbook` on mount) over message-scraped `messageSheets`.
  `hasPageArtifact`/`hasSlidesArtifact` key off `a.mode`. Flag OFF → legacy `SlidesPanel`/ArtifactFrame empties.
LANDMINE: `pptx_executor.py` AST gate forbids `getattr` but the slides prompt's `style_chart_text` helper needs it →
`PPTX_ALLOWED_BUILTINS={'getattr','hasattr'}`. LANDMINE: native pptx charts crash on empty categories → slides prompt
DATA SAFETY rule (KPI/text slide for non-categorical vizs).

---

## TL;DR stack
FastAPI (backend, `/app/backend`) + Nuxt3/Vue3 SPA (`/app/frontend`, `ssr:false` → `nuxt generate` static).
Postgres 18 + pgvector. Redis. LLM = **OpenRouter only** (Dash `custom` provider, Fernet key per org).
Container `ca-app` (host :3007 → internal 3000), `ca-postgres` (:5439), `ca-redis`. DB `dash`/`dash`/`REDACTED_DBPW`.
Admin `admin@cityagent.io`/`REDACTED_PW`. Org 55278108-547e-4546-b2bc-e72c6f92320e (flags ON via DB overrides).
**Stack file = `docker-compose.build.yaml` ONLY** (plain `docker-compose.yaml` = different project = empty DB).

---

## Repo layout (key dirs)
```
backend/
  main.py                      # app factory; ALL router includes; startup hooks (load_overrides_from_db ~L437)
  app/
    ai/
      agent_v2.py              # planner/execute/reflect loop (CORE — edit minimally)
      context_hub.py           # registers context builders (CORE)
      context_view.py          # exposes context sections (CORE)
      tools/
        base.py                # Tool abstract base (run_stream → ToolEvent)
        metadata.py            # ToolMetadata
        implementations/       # DROP A FILE = auto-registered internal tool (pkgutil)
        mcp/                   # MCP_TOOLS dict: create_data, create_artifact, create_report...
      context/builders/        # context builders (+ register in context_hub)
      brain/                   # 2nd-brain: distiller, knowledge_proposer, brain_graph
    data_sources/
      clients/                 # <type>_client.py per connector (BaseClient: test_connection/get_schemas/execute_query)
    models/                    # SQLAlchemy ORM (data_source, report, artifact, visualization, studio, scheduled_prompt...)
    routes/                    # FastAPI routers (one prefix each)
    services/                  # business logic (data_source_service, report_service, notification_service...)
      report_delivery/         # v1.37 clean-email engine (see below)
    schemas/
      data_source_registry.py  # 46 connectors: Config + Credentials per type
    settings/
      hybrid_flags.py          # HYBRID_* flags (property + UPGRADE_FLAGS + snapshot)
    alembic/                   # migrations (chain off TRUE single head)
frontend/
  pages/                       # routes (studios/[id]/index.vue = studio detail w/ tabs)
  components/studio/           # StudioChat/Connectors/Reports/Channels/Email/Intelligence... (one per tab)
  components/dashboard/        # ArtifactFrame.vue (sandboxed iframe render)
  composables/useAppNav.ts     # nav model (groups/tabs) — single source for TopNav + AppRail
  utils/artifactIframe.ts      # posts data into artifact iframe
folder-sync-agent/             # standalone desktop ingest agent (baked at /app/folder-sync-agent)
reference/dash/                # READ-ONLY blueprint, NOT run. Don't import.
```

---

## Extension patterns (the high-value part — how to add things fast)

### Add an agent tool (internal)
Drop `app/ai/tools/implementations/my_tool.py` with `class MyTool(Tool)` → auto-discovered by
`implementations/__init__.py` (pkgutil + issubclass). Implement `metadata` (ToolMetadata) +
`async run_stream(tool_input, runtime_ctx)` yielding `ToolStart/ToolProgress/ToolComplete/ToolError`.
`runtime_ctx` carries db/org/completion/report/user. **Must inherit `Tool` or it won't register.**
Templates: `mcp/create_data.py` (query→viz), `mcp/create_artifact.py` (vizs→dashboard/slides), `implementations/run_eval.py`.

### Add a data-source type (connector)
1. `schemas/data_source_registry.py` → `<Type>Config` + `<Type>Credentials` + registry entry.
2. `data_sources/clients/<type>_client.py` → inherit `BaseClient`, implement `test_connection`/`get_schemas`/`execute_query` (+ Capabilities).
3. File-based ingest path = `services/data_source_service.py::create_data_source_from_file`.
   ⚠️ **GREENLET LANDMINE:** that fn commits internally → expires ORM objects. Capture org_id/user_id/file_name as
   strings up-front; RE-QUERY rows fresh after ingest. Never touch expired ORM objects.

### Add a HYBRID flag (3-place or it's invisible)
`settings/hybrid_flags.py`: (1) `@property HYBRID_X`, (2) `UPGRADE_FLAGS["HYBRID_X"]={label,role,category,status,note}`,
(3) add to `snapshot()`. Default OFF. Use `from app.settings.hybrid_flags import flags; if flags.HYBRID_X:`.
ON per-org via DB `organization_settings.config.hybrid_overrides` (loaded at boot — a bare `docker exec python`
does NOT trigger that load, so flag reads there mislead). **Absent from UPGRADE_FLAGS = invisible in UI + PUT 400s.**

### Add a context builder
`ai/context/builders/X_context_builder.py` + register in `context_hub.py` + section in `context_view.py` +
inject in `agent_v2.py`. **Touches 3 CORE files** (rebase tax) — mirror the brain/knowledge path exactly.

### Add a migration
Chain off the **TRUE single head** (a revision no one lists as `down_revision`, accounting for **tuple**
down_revisions in merge migrations — naive head-finding gives false multiples). Guard PG-only DDL with
`op.get_bind().dialect.name == "postgresql"`. Flags need NO migration; new tables do. Current head **`trigger1`** (chain `trigger1 → biuplift1 → sidesort1 → fileref1`; the old map note "`sidesort1`" was stale — `biuplift1` sat above it).

### Add a frontend studio tab
`pages/studios/[id]/index.vue`: add nav item (group + label) + `v-else-if="activeTab==='x'"` → `<StudioX/>`.
New nav GROUP → `composables/useAppNav.ts`. ⚠️ **Nuxt auto-import landmine:** a component under
`components/<dir>/X.vue` is registered as `<DirX>` UNLESS filename already starts with `<Dir>` → bare `<X>`
renders nothing. Fix = name it `DirX.vue` or explicit-import. New component not picked up until `yarn dev` restart.
FE API calls use `useMyFetch` (auto Authorization + X-Organization-Id, prepends `/api`) → use BARE paths.

---

## Routes (mounted in main.py)
Org-scoped calls need header `X-Organization-Id`. Login `POST /api/auth/jwt/login` (form `username/password`).
Key prefixes: `/api/data_sources`, `/api/reports`, `/api/knowledge`, `/api/studios/{id}/...`
(channels/smtp/scheduled-reports), `/api/organization/hybrid-flags/{env}`, `/api/changelog`, `/api/sync`,
`/api/templates`, `/api/intelligence`, `/api/ext/telegram/{studio_id}/webhook`, `/api/tasks` (Work Task Runtime — durable Cowork tasks + event log + approvals + outputs, `HYBRID_TASK_RUNTIME`-gated). Report create body uses
`title` + `data_sources` (NOT name/data_source_ids — silently ignored). Completions: poll `GET /reports/{id}/completions`.

## One-click dashboard in chat (how it works today)
Agent → `create_data` (N times: prompt→SQL→Visualization/Step, result-cache aware) → `create_artifact`
(`mode="page"|"slides"`, auto-selects top-10 vizs OR explicit `viz_ids`) → `Artifact(html_content, content_json)`
→ `components/dashboard/ArtifactFrame.vue` renders sandboxed iframe (fullscreen broadcasts to 2nd iframe).
**No single "whole dashboard from one prompt" tool yet** — that's ROADMAP F01 `compose_dashboard`.

## v1.37 report_delivery (clean scheduled email)
`services/report_delivery/`: `contract.py` (FROZEN: DeliveryContext/Parts, register_renderer, async `classify`),
`extract.py` (sanitize chat → clean result), `template.py`, `assembler.py` (`build_parts`→`deliver`, per-agent SMTP,
inline-cid, ×3 DNS retry), `renderers/{result,dashboard,artifact,workflow}.py` (auto-imported). Flow:
`scheduled_prompt_service.scheduled_run_prompt` (cron, claim-once) → completion → `notification_service.send_scheduled_prompt_results`
→ (flag `HYBRID_RICH_REPORT_EMAIL`) `assembler.deliver`. SMTP precedence studio→ai_mailbox→org→global via
`email_client_resolver.resolve_outbound`. Flags `HYBRID_AGENT_REPORTS` + `HYBRID_RICH_REPORT_EMAIL`.

---

## Deploy / iterate
- **Hot backend (.py):** `docker cp <f> ca-app:/app/backend/... && docker exec ca-app /opt/venv/bin/python -m py_compile <f> && docker restart ca-app` (restart KEEPS cp'd files; `--force-recreate` REVERTS to image).
- **Hot FE:** `scripts/fe-sync.sh` (host `nuxt generate` + docker cp → `ca-app:/app/frontend/dist`, EPHEMERAL). Fast-dev = `cd frontend && DASH_BACKEND=127.0.0.1:3007 yarn dev` (:3000).
- **Durable bake:** `DOCKER_BUILDKIT=1 docker build -t cityagent-analytics:dev .` (or `scripts/build.sh` pre-pulls bases w/ retry) → `docker compose -f docker-compose.build.yaml up -d --force-recreate app`.
  🔴 **NEVER force-recreate onto a stale/un-rebuilt image** — DB ahead of image migrations = broken app. Verify the new image contains your code + migration FIRST; restore via docker cp backend + fe-sync. Build can flake at `npm install -g yarn` (env network, not code).
- **Verify:** `curl :3007/health`, check 4 delivery modes + routes, flags loaded from DB overrides.

## rtk hook noise
`rtk` mangles `ls`/`grep`/`wc`/`docker logs` → returns summarized stubs (false "empty"/"0 bytes"). Use
`rtk proxy <cmd>`, `find`, or `python3 -c` for raw output; read large files with the Read tool.

## Versioning discipline (every ship)
Bump `VERSION_HYBRID` + prepend `CHANGELOG_HYBRID.md` entry (top-level bullets = plain user copy, indented = tech).
Append dated entry to `DEVLOG.md`. Update `README.md` + this map if load-bearing paths changed. Surfaced as 🔔 What's-new bell.

---

## Top landmines (condensed — full list in CLAUDE.md)
1. Stack ONLY on `docker-compose.build.yaml`. 2. Flags UI/DB-owned — never re-add `HYBRID_*` to compose/.env.
3. Nuxt auto-import `<DirX>` prefix rule. 4. Greenlet expiry after `create_data_source_from_file` commit.
5. Alembic tuple down_revision → verify true head. 6. Never force-recreate onto stale image. 7. PG18 data dir =
`/var/lib/postgresql` (mount parent). 8. Babel pinned 7.x (artifact render). 9. LDAP login config = DB via
`get_effective_ldap_*` (NOT file). 10. Secrets Fernet-encrypted, never returned. 11. `reference/dash` = read-only, don't import.
```
