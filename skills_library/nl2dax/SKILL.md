---
name: nl2dax
when: on_intent
description: Turn a natural-language question into correct DAX grounded in the Power BI / Fabric semantic model — measures, columns, relationships, filter context — instead of guessing a query. DAX fails silently on filter context and relationship direction; this skill makes NL→DAX methodical: reuse existing measures first, respect the model, and state the filter context.
version: 1
scope: org
category: Analytics
when_to_use: >
  On any question against a Power BI / Fabric / tabular (Analysis Services) datasource
  that must be answered in DAX. Run to build a grounded DAX query — reusing model
  measures before authoring new expressions.
---

# nl2dax

DAX is not SQL: the answer depends on filter context and relationship direction, not just
tables. A query that looks right can return a total that ignores the slicer. This skill
grounds NL→DAX in the actual model so the number respects the business logic already built.

## The method

1. **Read the model.** Enumerate tables, columns, RELATIONSHIPS (direction, active/inactive),
   and — critically — the EXISTING measures. The model's measures already encode the
   business logic.
2. **Reuse before you author.** If a measure already computes the asked quantity
   (`[Total Revenue]`, `[Active Customers]`), USE it. Only write new DAX when none fits.
3. **Map filters to filter context.** "last quarter", "by region" → `CALCULATE` +
   the right dimension columns, honoring the model's date table and relationships.
4. **Respect relationship direction.** Cross-filter only where the model allows; use
   `USERELATIONSHIP` for inactive relationships instead of inventing joins.
5. **State the filter context** you assumed, so the user can confirm the grain.

## Interpretation rules (guardrails)

- **Measures first.** Reuse governed measures over ad-hoc column aggregation — same
  accuracy unlock as `semantic-first`.
- **Filter context is explicit.** Say what `CALCULATE` context you applied.
- **Don't fight the model.** No relationships the model doesn't have; no bidirectional
  filtering the model forbids.
- **Date table.** Time intelligence uses the model's marked date table, not raw dates.
- **Name reused measures** so the answer is auditable against the report.

## Output shape

- **DAX** (a `DEFINE`/`EVALUATE` or measure expression), reusing named model measures.
- **Filter context** stated in words.
- **Reused vs new:** which measures came from the model, which you authored.

## Worked example

> **Question:** "revenue by region, last quarter"
> **Model:** measure `[Total Revenue]` exists; `Date`[marked], `Customer`[Region].
> **DAX:**
> ```
> EVALUATE
> SUMMARIZECOLUMNS(
>   Customer[Region],
>   FILTER(ALL(Date), Date[Quarter] = PREVIOUSQUARTER),
>   "Revenue", [Total Revenue]
> )
> ```
> **Reused:** `[Total Revenue]` (governed). **Context:** previous quarter, by region.

## Related

- `model-describe` (skill) — descriptions that make the model AI-readable for this.
- `dax-optimize` (skill) — tighten the DAX this produces.
- `semantic-first` (skill) — the reuse-governed-definition discipline, applied to DAX.
- `schema-linking` (skill) — the SQL-side analogue for non-PBI sources.
