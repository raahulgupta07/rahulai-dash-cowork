# Upstream Gap Plan — bagofwords v0.0.435 → 0.0.441

> **STATUS 2026-07-09 — ALL 8 BUILT as v1.176.0 (source-only, NOT baked, NOT pushed).** P1 xlsx/BOM · P2 Oracle thick/TCPS · P3 ServiceNow · P4 Triggers (mig `trigger1`) · P5 OpenSearch · P6 evidence · P7 QVD progress · P8 X tile. All backend files py_compile clean; single alembic head `trigger1`. PENDING: bake (`build.sh` — mirror Oracle Instant Client into main `Dockerfile` base stage) + fe-sync FE (automations page, ReviewTab, MCP tile) + live connector tests (real instance URL+creds) + enable flags per-org b2bec83d.


> Gap analysis of upstream releases **after our last port (0.0.433 / v1.175.0)** vs our hybrid fork.
> Source: github.com/bagofwords1/bagofwords/releases. Verified against code 2026-07-09.
> Rule per ship: bump `VERSION_HYBRID` + prepend `CHANGELOG_HYBRID.md` + append `DEVLOG.md`. New behavior = flag-gated default-OFF.

---

## Already covered — NO work

| Upstream | Status | Evidence |
|---|---|---|
| #577 sandbox self-correct feedback loop | ✅ have | `code_execution.py:2207` `security_retry_budget` self-heal (blocked code+error → coder → regen) |
| #554 `wait` tool (Agent V2 pause/resume) | ✅ have | `ai/tools/implementations/wait.py` + `schemas/wait.py` |
| #556 report rerun for artifact dashboards | ✅ have | `POST /reports/{id}/rerun?artifact_id=` + `report_service._rerun_one_viz` |
| #555 scope agent-prompt visibility to membership | ✅ parity | instruction visibility derived from `data_source` `manage_instructions` perm |
| #575 / #576 / #558 FE bug fixes (prosemirror, Usage tab, chips) | N/A | our FE diverged from upstream editor/profile components |
| #565 WhatsApp reply fix | ~ partial | our WhatsApp channel = separate `external_platform` arch |

---

## Work items — ranked by ROI

### P1 — Excel .xlsx export + CSV UTF-8 BOM  (#559)   [~1–2 hr, EASY WIN]
**Gap:** `routes/step.py::export_step` = CSV only, `df.to_csv()` with **no BOM** → non-ASCII (Hebrew/Burmese/Thai) mojibake in Excel. No xlsx option anywhere.
**Fix:**
- `step.py::export_step` add `?format=csv|xlsx`; xlsx via openpyxl (already vendored) served `application/vnd.openxmlformats-…sheet`.
- Prepend UTF-8 BOM (`utf-8-sig`) on EVERY CSV emit: step export, email attachment (`report_delivery`), any client CSV path.
- RFC 6266 `filename*` for unicode widget titles (current filename strips non-alnum → drops unicode).
**Verify:** export a Hebrew-header step → open in Excel → headers correct; xlsx opens.
**Flag:** none (bug fix). **Files:** `routes/step.py`, `services/report_delivery/*`, any CSV writer.

### P2 — Oracle thick-mode + TCPS/TLS  (#548)   [~half day]
**Gap:** `oracledb` **thin only**. Legacy Oracle (pre-12.1, 10G verifier → DPY-3015, Native Network Encryption) fails at connect. No TCPS listener support, no verify-ssl toggle.
**Fix:**
- Bundle Oracle Instant Client 19c (amd64+arm64) in `Dockerfile.base` (heavy-base layer, built once).
- Backend switches driver to **thick** at startup when libs present (thick = superset of thin; hosts without libs stay thin). Env `ORACLE_THICK_MODE=0` forces thin.
- Registry `OracleConfig`: add `use_tcps` (TLS SQL*Net) + `verify_ssl` (thin-only; disable for internal CA).
**Verify:** connect to a TCPS-only listener + a pre-12.1 account.
**Flag:** none (additive; existing thin connections unaffected). **Files:** `Dockerfile.base`, `schemas/data_source_registry.py`, `data_sources/clients/oracledb_client.py`, startup hook in `main.py`.
**Risk:** base-image rebuild (`scripts/build.sh --rebuild-base`), +~200MB image.

### P3 — ServiceNow connector (beta)  (#563)   [~1 day]
**Gap:** MISSING. Biggest ITSM system; we already ship OpenProject+GLPI (same ITSM lane).
**Fix (native, mirrors OpenProject/GLPI):**
- `schemas/data_source_registry.py`: `ServiceNowConfig`(instance url) + `ServiceNowCredentials`(basic user/pw OR oauth).
- `data_sources/clients/servicenow_client.py`: REST Table API, encoded queries; bulk schema discovery from `sys_db_object`+`sys_dictionary` (resolve inherited fields incident ⊂ task, reference fields → FK); curated default table set + `tables` override + `discover_all` for `u_*`/`x_*`; display values on by default.
- Actionable error when instance user lacks metadata read (ServiceNow returns HTTP 200 + empty).
- **Query Guard**: add `_POLICY_BY_TYPE['servicenow']` if per-user row filtering wanted (assigned_to/opened_by).
**Flag:** `HYBRID_SERVICENOW` (3-place, default OFF). **Verify:** connect demo instance → discover incident/change/cmdb → query.

### P4 — Triggers / Automations  (#562)   [~1 day]
**Gap:** have `scheduled_prompt` + telegram/sync webhooks, but NO user-owned webhook → spawn agent session, no report-per-run routing, no unified Automations page.
**Fix:**
- Model `Trigger` (owner_user_id, studio/agent binding, webhook secret, target report routing). Mig.
- `routes/triggers.py`: CRUD + public `POST /api/ext/trigger/{id}` (HMAC-verify) → spawn completion (reuse `ReportService.create_report` + `CompletionService`, like telegram webhook).
- Report-per-run routing for scheduled tasks (each run → own report vs append).
- FE `pages/automations/index.vue` + nav item.
**Flag:** `HYBRID_TRIGGERS` (default OFF). **Verify:** curl signed payload → new session + routed report.

### P5 — OpenSearch connector  (#560)   [~half day]
**Gap:** MISSING. Indices/aliases/data-streams via query DSL, aggregations, or SQL.
**Fix (native):** `OpenSearchConfig`(hosts, auth) + `opensearch_client.py` (opensearch-py; schema from mappings; execute query DSL + SQL plugin passthrough).
**Flag:** `HYBRID_OPENSEARCH` (default OFF).

### P6 — AI-suggestion evidence in review  (#573)   [~half day]
**Gap:** `knowledge_proposer` proposals carry no "why suggested" evidence. Review tab shows the change, not the reason.
**Fix:**
- Add `evidence` (short text) to proposed-instruction / knowledge proposal payload (model col or `structured_data['evidence']`, no mig if latter).
- `knowledge_proposer` writes a 1-line reason (source completion / 👎 signal that triggered it).
- FE Review hover card + instruction detail render evidence line.
**Flag:** rides existing proposer flags. **Verify:** 👎 → proposal shows evidence.

### P7 — QVD indexing progress  (#564)   [~2–3 hr]   [LOW]
**Gap:** QVD ingest has no per-file progress / stop / size / duration.
**Fix:** emit per-file indexing progress events (reuse `connector_sync.log_step` status/rows pattern) + stop control + file size/duration in the sync payload; FE render in existing sync log.

### P8 — X (Twitter) MCP catalog tile  (#553)   [~1 hr]   [LOW]
**Gap:** generic MCP works (user adds manually); no first-party tile.
**Fix:** add X MCP (`https://api.x.com/mcp`, bearer app-only) as a one-click catalog tile in the connector hub. Cosmetic.

---

## Suggested sequence
1. **P1** (xlsx/BOM) — ship first, tiny, real i18n bug.
2. **P2** (Oracle thick) — needs base rebuild; batch with any other base change.
3. **P3** (ServiceNow) — highest new-value connector, reuses OpenProject/GLPI+Query-Guard pattern.
4. **P5 / P6** — medium, independent.
5. **P4** (Triggers) — larger surface (model+mig+FE page).
6. **P7 / P8** — polish, when convenient.

Bundle P1+P6+P7+P8 (no base rebuild, no mig-heavy) into one FE/BE hot-cp ship; P2 (base) + P3/P5 (connectors, mig-light) into a bake. Each connector = flag-gated default-OFF, enable per-org on `b2bec83d` after live test (needs real instance URL+creds — same "mechanics-proven-on-samples, live-pull pending" caveat as OpenProject/GLPI).
