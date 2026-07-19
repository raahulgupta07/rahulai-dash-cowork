---
name: semantic-model-builder
description: Build a shared semantic layer over raw data — governed metric definitions (with formulas), dimensions, and grain — so every answer uses ONE agreed definition of "revenue", "active user", "success rate". Turns ad-hoc SQL into a consistent, reusable model. The foundation that makes numbers reconcilable.
version: 1
scope: org
category: Analytics
when: on_upload
when_to_use: >
  (1) ON UPLOAD — after a new source is profiled, propose the core metrics + dimensions so
  the agent answers with governed definitions from day one. (2) ON INTENT — "define our
  metrics / build a semantic model / what does <metric> mean / standardise these numbers".
  Outputs land as PENDING for human approval — never auto-commit a definition.
---

# semantic-model-builder

Without a semantic layer, every question re-invents "revenue" and no two numbers agree.
This skill proposes the governed definitions once — measure formulas, the dimensions they
slice by, the grain — so the whole agent speaks one language. The cure for the
reconciliation problem, applied upstream.

## The method

1. **Identify measures.** From the profiled columns, the numeric facts worth a governed
   metric (amount, count, duration). For each, propose a formula (SUM, COUNT DISTINCT,
   a ratio num/den) — a FULL expression, not a bare aggregate.
2. **Identify dimensions.** The columns you slice BY — categorical + date. Note grain
   (one row per what) so aggregations are unambiguous.
3. **Name + define plainly.** Business name, plain-language definition, the formula, the
   grain, units. "Success rate = successful_calls / total_calls, per channel, %."
4. **Attach synonyms.** The words users actually say ("revenue" = "sales" = "GMV") so
   `resolve_metric` matches natural language.
5. **Propose as PENDING.** Land each as a pending `metric_definition` / glossary entry in
   Review — the user approves before it governs answers.

## Interpretation rules (guardrails)

- **Formulas are full expressions.** `metric_definition.sql_calc` is a complete SELECT
  calc, never a bare aggregate — a known landmine here.
- **Ratios carry their parts.** Define numerator AND denominator so what-if / diagnostics
  can decompose them.
- **Propose, never impose.** Definitions land pending; the human owns the governed meaning.
- **One definition per concept.** If two candidate formulas exist, surface both and ask —
  don't silently pick, that recreates the reconciliation gap.
- **Scope + no leak.** Definitions belong to this org/agent; never carry one org's meaning
  into another.

## Output shape

- **Proposed metrics:** name · formula · grain · units · synonyms — each marked PENDING.
- **Proposed dimensions:** the slice-by columns + grain note.
- **Next:** "approve in Review to make these govern every answer."

## Worked example

> **On upload of `crm_calls`:**
>
> **Proposed 3 metrics + 4 dimensions (pending your approval):**
> - **Success rate** = `SUM(success)/COUNT(*)` per channel · % · syn: "conversion", "win rate"
> - **Total calls** = `COUNT(*)` · syn: "volume"
> - **Avg handle time** = `AVG(duration_s)` · seconds
> - Dimensions: channel, region, agent, date (day grain).
> Approve in Review → every future answer uses these, and numbers reconcile.

## Related

- `resolve_metric` (tool) — resolves NL to these governed definitions.
- `schema-mapper` (skill) — the grain/joins these metrics assume.
- `data-catalog-entry` (skill) — documents each metric/table for discovery.
- `metric-reconciliation` (skill) — what this prevents.
