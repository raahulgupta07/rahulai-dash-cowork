---
name: source-router
when: on_intent
description: With many databases connected — warehouses, semantic models, lakehouses, uploaded files — pick the ONE most relevant source to answer a question before querying it. This is Microsoft Fabric's data-agent pattern: identify the best source (governed semantic model > curated warehouse > raw lake > ad-hoc upload), then query only that. Prevents cross-source confusion and stale/duplicate answers.
version: 1
scope: org
category: Analytics
when_to_use: >
  When MULTIPLE datasources are connected and a question could be answered from more
  than one. Run FIRST to route the question to the single best source, then let
  schema-linking bind tables within it.
---

# source-router

Ten connectors online. "How many active customers?" could hit the CRM, the warehouse,
or a spreadsheet — and each may give a different number. Routing to the RIGHT source
first is what keeps answers consistent and governed.

## The method

1. **Classify the question** — which domain/entity (sales, support, finance, HR), what
   grain, how fresh it must be.
2. **Score each connected source** on: does it contain the entity? is it governed
   (semantic model / approved metrics) vs raw? freshness? scope (is the agent/user meant
   to use it?)? granularity match?
3. **Prefer governed over raw.** Order: governed semantic model / approved metric →
   curated warehouse table → raw lakehouse/DB → ad-hoc uploaded file. A governed source
   gives the business-blessed number.
4. **Route to ONE** (or an explicit, named few). State which source and why.
5. **Hand off:** the chosen source → `schema-linking` for table/column binding, or
   `semantic-first` if that source exposes a governed metric.

## Interpretation rules (guardrails)

- **Governed beats raw.** A semantic model / approved metric wins over an ad-hoc query
  on raw tables — every time.
- **One source per answer** unless the question is explicitly cross-source; then name each.
- **Respect scope.** Only route to sources this agent/user is entitled to (Query Guard).
- **Name the choice.** "Answered from the *Sales warehouse* (governed), not the CRM
  upload" — auditable.
- **Freshness matters.** Prefer the source whose data covers the asked period.

## Output shape

- **Chosen source** + one-line why (governed/fresh/in-scope).
- **Runners-up** it beat, briefly.
- **Handoff:** to schema-linking / semantic-first within that source.

## Worked example

> **Question:** "active customers this month"
> **Sources:** CRM upload · Sales warehouse (governed *Active Customer* metric) · raw lake.
> **Route:** Sales warehouse — it has a governed *Active Customer* definition, is fresh
> to this month, and is in scope. Beats CRM upload (ad-hoc, may double-count) and lake
> (raw, no definition).
> → hand to `semantic-first` (governed metric exists).

## Related

- `schema-linking` (skill) — binds tables once the source is chosen.
- `semantic-first` (skill) — use the governed metric of the chosen source.
- `metric-reconciliation` (skill) — when two sources still disagree.
