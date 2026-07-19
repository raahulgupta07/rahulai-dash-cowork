---
name: query-validation
description: Review a SQL query before trusting its result — correctness, grain, join fan-out, null handling, filter logic, and performance. Catches the silent errors that return a number that looks right but is wrong (double-count from a fan-out join, a filter that drops nulls, wrong date boundary). The self-check the agent runs on its own SQL before answering.
version: 1
scope: org
category: Analytics
when_to_use: >
  Run automatically before executing any non-trivial generated SQL (joins, aggregates,
  window functions, date ranges), and on request — "check this query / is this SQL right /
  why does this number look off". Especially before a high-stakes or exported number.
---

# query-validation

A wrong query returns a confident wrong number. This skill is the pre-flight check: it
inspects the SQL for the handful of errors that silently corrupt aggregates, so the agent
catches them before the user does.

## The method — the checklist

1. **Grain & fan-out.** Does any join multiply rows? Join on a non-unique key → the sum
   inflates. Confirm each join is 1:1 or 1:many in the intended direction.
2. **Aggregation correctness.** GROUP BY covers every non-aggregated column? COUNT vs
   COUNT(DISTINCT)? AVG over the right grain (row vs entity)?
3. **Null handling.** NULLs in a filtered column silently drop rows; NULLs in a SUM are
   skipped; `x != 'A'` excludes NULL x. Intended?
4. **Filter & date boundaries.** `BETWEEN` inclusive both ends? Timezone? "This month" =
   the right window? Off-by-one on dates is the classic silent error.
5. **Denominator integrity.** Rates: is the denominator the right population (not
   post-filter)? Divide-by-zero guarded?
6. **Performance sanity.** Missing filter → full scan? A cartesian join? Flag if the query
   will be slow or huge, but never let performance change the ANSWER.

## Interpretation rules (guardrails)

- **Correctness beats speed.** Never rewrite for performance in a way that changes results.
- **State the grain you assumed.** "One row per call" — if that's wrong, the number is.
- **A fan-out is a bug, not a style issue.** Flag it CRITICAL; it double-counts.
- **Show the fix, not just the flaw.** Propose the corrected SQL.

## Output shape

- **Verdict:** PASS / FIX-NEEDED + the single most dangerous issue.
- **Findings:** each check pass/fail with the line + why it corrupts the result.
- **Corrected SQL:** if FIX-NEEDED.

## Worked example

> **Query:** `SELECT SUM(amount) FROM orders o JOIN items i ON o.id=i.order_id`
>
> **FIX-NEEDED — fan-out double-counts.**
> Joining orders→items is 1:many, so `SUM(amount)` repeats each order's amount once per
> item. Fix: aggregate items first, or `SUM(amount)` from `orders` alone.

## Related

- `schema-mapper` (skill) — the join grain this checks against.
- `metric-reconciliation` (skill) — when validated queries still disagree.
- `data-quality-audit` (skill) — data-level issues vs query-level issues.
