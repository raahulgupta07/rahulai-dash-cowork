---
name: metric-reconciliation
description: Investigate why two sources report different numbers for the "same" metric — dashboard vs export, this table vs that, my number vs finance's. Systematically decomposes the gap into definition, filter, grain, timing, and data differences until it reconciles. The "which number is right and why don't they match" skill.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on discrepancy intent: "these don't match / dashboard says X but export says Y /
  why is finance's number different / reconcile these / which is right". Also proactively
  when the agent computes a number that contradicts a previously stated one.
---

# metric-reconciliation

Two numbers for one metric erodes all trust. This skill finds the WHY of the gap
methodically, so the answer is "they differ because A counts refunds and B doesn't — the
true figure is X", not "I'm not sure which is right".

## The method — decompose the gap

Walk the five sources of divergence in order; each explains part of the delta:

1. **Definition.** Same metric name, different formula? (gross vs net, incl/excl tax,
   distinct vs total). The most common cause — check first.
2. **Filter / population.** Different WHERE? (one excludes test accounts, cancelled,
   internal). Different segment or date range.
3. **Grain.** Counting at different levels — orders vs line-items, user vs session.
4. **Timing.** Different as-of / refresh time, timezone boundary, or one includes today's
   partial data.
5. **Data.** Different source table, one stale, one has dupes/nulls the other cleaned.

For each, quantify how much of the total gap it accounts for. Sum should close the delta.

## Interpretation rules (guardrails)

- **Attribute the whole gap.** Don't stop at the first cause — keep going until the
  residual is ~0, else there's an unexplained difference (a real bug).
- **Name the correct number.** Reconciliation must end with "the right figure is X because
  definition D is the governed one" — not just a list of differences.
- **Definitions are governed.** Resolve against the semantic layer (`resolve_metric`); a
  mismatch there is the fix, not a per-query patch.
- **Show the arithmetic.** "X (dashboard) − 1,200 refunds − 300 test = Y (export)."

## Output shape

- **Verdict:** the reconciled true number + which source was right (or neither).
- **Gap decomposition:** each cause with its magnitude, summing to the total delta.
- **Fix:** the definition/filter to standardise so they match next time.

## Worked example

> **User:** "Dashboard says 4,200 orders, export says 3,900. Why?"
>
> **Reconciled: 3,900 net orders is correct.**
> - Definition: dashboard counts gross (incl. cancelled) → +250
> - Filter: dashboard includes test accounts → +50
> - 4,200 − 250 cancelled − 50 test = 3,900. Gap fully explained.
> **Fix:** point the dashboard tile at the governed `net_orders` definition.

## Related

- `resolve_metric` (tool) — the governed definition to reconcile against.
- `query-validation` (skill) — rule out a query bug as the cause.
- `diagnostic-why` (skill) — once reconciled, explain the real movement.
