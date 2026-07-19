---
name: sql-to-business-logic
description: Translate a complex SQL query into plain business language — what it actually computes, which filters and joins it applies, and what the result means — so a non-technical stakeholder can verify the logic without reading SQL. Also runs in reverse as a comprehension check on the agent's own query.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger: "explain this query / what does this SQL do / put this in plain English /
  is this query doing what I asked". Also auto-attach a one-line plain-English gloss to any
  SQL the agent shows a business user.
---

# sql-to-business-logic

SQL hides its intent from the people who own the numbers. This skill states, in plain
words, exactly what a query counts, filters, and returns — so a stakeholder can confirm
"yes, that's what I meant" before trusting the result.

## The method

1. **State the outcome first.** One sentence: "This returns monthly revenue per region for
   completed orders in 2025."
2. **Walk the logic in business terms.** Source ("from orders"), filters ("only completed,
   excludes test accounts"), joins ("matched to their region"), grouping ("by month and
   region"), measure ("summing order value").
3. **Surface the assumptions.** What's included/excluded that a reader might not expect
   (refunds? tax? cancelled?).
4. **Name the grain of the result.** "One row per region per month."

## Interpretation rules (guardrails)

- **No SQL vocabulary.** "Matched to" not "LEFT JOIN"; "only" not "WHERE".
- **Lead with what, not how.** The reader wants the meaning, then the mechanics.
- **Call out the silent exclusions.** Filters that drop rows are the thing stakeholders
  most often disagree with — make them explicit.
- **Faithful, not flattering.** If the query does something odd, say so — this doubles as a
  bug check.

## Output shape

- **In one line:** what the query returns.
- **How it's built:** source → filters → joins → group → measure, in plain words.
- **Watch-outs:** the notable inclusions/exclusions + the result grain.

## Worked example

> **Query:** revenue by region, completed orders, excluding test accounts, 2025.
>
> **In one line:** total 2025 sales for each region, counting only finished orders.
> **How:** starts from all orders → keeps completed ones, drops test accounts → attaches
> each order's region → adds up order value per region.
> **Watch-out:** excludes cancelled and test orders; includes tax. One row per region.

## Related

- `data-catalog-entry` (skill) — the plain column names used here.
- `query-validation` (skill) — the correctness check alongside this comprehension check.
- `methodology-explainer` (skill) — same idea for a whole analysis, not one query.
