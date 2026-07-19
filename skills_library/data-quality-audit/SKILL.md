---
name: data-quality-audit
description: Comprehensive quality assessment of a dataset against schema constraints, business rules, and freshness — nulls, duplicates, referential integrity, out-of-range values, staleness. Run before trusting data or when a stakeholder reports "the numbers look wrong". Produces a severity-scored scorecard (CRITICAL/HIGH/MEDIUM/LOW), not just a null count.
version: 1
scope: org
category: Analytics
when: on_upload
when_to_use: >
  (1) ON UPLOAD — auto-run when a new data source is ingested, so the agent knows the
  data's trust level before answering anything. (2) ON INTENT — "is this data clean / can
  I trust these numbers / audit this table / why does this look off". Also before any
  high-stakes diagnostic or forecast, gate on a quick quality read.
---

# data-quality-audit

Every answer inherits the quality of its data. This skill scores that quality BEFORE the
agent builds on it — so "success rate = 63.3%" carries "(clean)" or "(3.1% nulls in
channel — treat with care)". The trust gate for everything downstream.

## The method

1. **Null audit** — per-column null %, via `inspect_data`. Flag any measure/key column
   above a threshold (default 5%); a null KEY is CRITICAL, a null label is HIGH.
2. **Duplicate detection** — full-row dupes AND key-level dupes (same id repeated). Key
   dupes silently double-count every aggregate — CRITICAL.
3. **Referential integrity** — for inferred/declared FKs, count orphan rows (child key
   with no parent). Orphans break joins → undercount.
4. **Value-range validation** — measures within plausible bounds (rates ∈ [0,100], counts
   ≥ 0, dates not in the future), categorical columns within an expected value set.
5. **Freshness** — latest timestamp vs expected cadence. Stale data = answers about "now"
   that are actually about last month.
6. **Score** — map each finding to a dimension (completeness / uniqueness / validity /
   consistency / timeliness) with a severity. Roll up to one trust grade.

## Interpretation rules (guardrails)

- **Severity, not just presence.** A 0.2% null in a comment field ≠ a 40% null in the
  revenue column. Weight by column role (key > measure > label) and magnitude.
- **Don't block the answer — annotate it.** A MEDIUM issue rides along as a caveat; only
  a CRITICAL (key dupes, empty measure) should stop a high-stakes claim.
- **Duplicates before sums.** Always check key uniqueness before reporting any total or
  average — the single most common silent error.
- **Freshness is relative to the question.** "This year" tolerates week-old data; "today"
  does not. State the data's as-of date.
- **Nulls never win a ranking.** Tie to `clean_ranking_result` — a null/blank must never
  surface as "the top category".

## Output shape

- **Trust grade:** one line — CLEAN / USE-WITH-CARE / DO-NOT-TRUST + the single worst issue.
- **Scorecard:** the 5 dimensions, each pass/fail with the offending column + severity.
- **So-what:** which downstream answers this affects, and the caveat to carry.

## Worked example

> **On upload of `crm_calls.csv`:**
>
> **USE-WITH-CARE — channel column 6.1% null (HIGH).**
> - completeness ✗ channel 6.1% null · uniqueness ✓ · validity ✓ · timeliness ✓ (as-of yesterday)
> - **So what:** channel-level breakdowns will drop ~6% of calls to "unknown" — exclude
>   nulls from denominators, and never let "unknown" rank as top channel.

## Related

- `data-profile` (skill) — column roles/cardinality this builds on.
- `schema-mapper` (skill) — supplies the FK relationships for the integrity check.
- `metric-reconciliation` (skill) — when two sources disagree, audit both.
- `inspect_data` (tool) — the null/range/dupe compute primitive.
