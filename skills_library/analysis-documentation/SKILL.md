---
name: analysis-documentation
description: Document an analysis so it's reproducible — the question, the data used, the method, the key steps/queries, the result, and the caveats. So anyone (or the agent later) can re-run it, trust it, or build on it. Turns a one-off answer into a durable, auditable artifact.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger: "document this / write this up / make this reproducible / save the methodology /
  how did we get this number". Also offer after a substantial multi-step analysis so the
  work isn't lost.
---

# analysis-documentation

An undocumented analysis can't be trusted or repeated — six weeks later no one knows how
the number was made. This skill captures the reproducible record: question → data → method
→ result → caveats, so the work survives and audits cleanly.

## The method

1. **Question.** The exact business question answered, and who asked/why.
2. **Data.** Sources, tables, date range, filters, as-of date — enough to re-pull.
3. **Method.** The steps in order, the key queries/tools, any transforms or assumptions.
4. **Result.** The headline number(s) + the supporting breakdown.
5. **Caveats.** Data quality issues, assumptions made, what would change the answer.
6. **Reproduce.** The minimum recipe to re-run and get the same result.

## Interpretation rules (guardrails)

- **Reproducible or it's not documentation.** Anyone following the steps must land on the
  same number — include the filters and as-of date that make it deterministic.
- **Assumptions are first-class.** Every choice (which definition, which filter) is
  recorded — they're where re-runs diverge.
- **Link, don't duplicate.** Reference the governed metrics/queries rather than re-pasting.
- **Persist as knowledge.** Store so `recall` surfaces it when the same question returns.

## Output shape

- **Header:** question · owner · date.
- **Recipe:** data → method → result → caveats, each concise.
- **Reproduce:** the steps/queries to re-run.

## Worked example

> **Analysis:** Q2 churn by plan tier.
> - **Question:** which plan tier drove the Q2 churn spike? (asked by Growth)
> - **Data:** `subscriptions` + `cancellations`, 2025-04→06, excl. trials, as-of Jul 1.
> - **Method:** churn = cancels/active per tier per month; ranked by contribution.
> - **Result:** Basic tier = 62% of the spike (churn 4.1%→7.8%).
> - **Caveats:** excludes trials; May had a billing incident (one-off).
> - **Reproduce:** re-run `churn_by_tier` query with the same window.

## Related

- `analysis-assumptions-log` (skill) — the assumptions tracked in step 5.
- `methodology-explainer` (skill) — explains the method to a stakeholder.
- `decision-memory` (skill) — recalls this next time the question returns.
