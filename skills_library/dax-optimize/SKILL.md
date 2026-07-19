---
name: dax-optimize
when: on_intent
description: Rewrite a DAX expression to be faster and correct — kill row-by-row context transition, replace repeated filters with variables, prefer set-based functions — without changing the result. Slow DAX usually means an anti-pattern (nested iterators, FILTER over a whole table, context transition in a loop), not a slow engine. This skill applies the known optimization playbook.
version: 1
scope: org
category: Analytics
when_to_use: >
  When a DAX query/measure is slow, or right after nl2dax authors new DAX, before it
  ships. Produces an equivalent, faster expression + the reason each change helps.
---

# dax-optimize

Most "slow Power BI" is one anti-pattern: `FILTER` over an entire table, an iterator
inside an iterator, or context transition fired per row. The engine is fast; the
expression asks it to do too much. This skill rewrites for the same result, less work.

## The method

1. **Read the expression + intent.** Confirm what it must return so a rewrite stays
   equivalent.
2. **Spot the anti-patterns:**
   - `FILTER(Table, …)` where `FILTER(ALL(col), …)` or a direct `CALCULATE` filter works.
   - Nested iterators (`SUMX` over `FILTER` over a table) → set-based / boolean filter.
   - Repeated sub-expressions → hoist into `VAR`.
   - Context transition (`CALCULATE`/measure ref) inside a row iterator on a big table.
   - `IF` chains that re-scan → `SWITCH`/variables.
3. **Rewrite** using variables, column filters over table filters, and set-based
   functions. Keep the result identical.
4. **Explain each change** and why it reduces work (fewer scans / no per-row transition).
5. **Note trade-offs** if a rewrite changes edge-case behavior (blanks, empty filter).

## Interpretation rules (guardrails)

- **Result-preserving.** Optimization must NOT change the number; if it might (blank
  handling), call it out.
- **Filter columns, not tables.** Prefer `FILTER(ALL(col))` / boolean filters over
  whole-table `FILTER`.
- **Variables for reuse.** Compute once, reuse — no repeated sub-expressions.
- **Measure, don't inline.** Reuse governed measures rather than re-deriving them.
- **Explain, don't just replace** — the user must trust the equivalence.

## Output shape

- **Optimized DAX.**
- **Changes:** each rewrite → the anti-pattern it removed → why it's faster.
- **Equivalence note:** confirmed same result, or edge cases flagged.

## Worked example

> **Before:** `SUMX(FILTER(Sales, Sales[Region]="West"), Sales[Amt])`
> **After:**
> ```
> CALCULATE(SUM(Sales[Amt]), Sales[Region] = "West")
> ```
> **Why:** replaces a per-row iterator + full-table `FILTER` with a single set-based
> `CALCULATE` filter — one scan, no context transition. Same result.

## Related

- `nl2dax` (skill) — authors the DAX this tightens.
- `model-bpa` (skill) — model-level issues that also cause slow DAX.
- `methodology-explainer` (skill) — explain the optimization to stakeholders.
