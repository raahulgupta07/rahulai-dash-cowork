---
name: budget-vs-actual
when: on_intent
description: Variance analysis for City Holdings finance — compare actuals against budget by company, cost-centre and month, compute variance and variance %, rank the biggest drivers and flag overspend. Pick this when someone asks "are we on budget", "where did we overspend", or "variance vs plan".
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks about budget vs actual / variance / over- or under-spend / on-plan
  by company, cost-centre, account or month. Needs an actuals table and a budget/plan table sharing
  company + cost-centre + account + period keys (MMK). Produces a variance table with %, favourable/
  unfavourable flags, and the ranked drivers.
---

# budget-vs-actual

Every City Holdings company runs to a budget, but the group only learns something when variance is
attributed — WHICH cost-centre, WHICH line, HOW much, and whether it's a timing blip or a real
overspend. This skill turns "we're 6% over" into "City Care pharmacy staff cost is 340m MMK over,
that's 71% of the group overspend".

## The method
1. **Align the two sources on a shared grain.** Join actuals to budget on company × cost-centre ×
   account × period. Missing on one side matters: budgeted-but-no-actual = under-run or not-yet-spent;
   actual-but-no-budget = unbudgeted spend (call it out explicitly).
2. **Compute variance per row.** Variance = Actual − Budget. Fix the sign convention by line type:
   for cost lines, Actual > Budget is UNFAVOURABLE (overspend); for revenue lines, Actual > Budget is
   FAVOURABLE. Variance % = Variance / Budget (guard Budget = 0 → show "n/a", not ∞).
3. **Roll up** to the level asked (company, cost-centre, or month) by summing variances, then recompute
   variance % from the summed budget — don't average row-level percentages.
4. **Rank the drivers.** Order by absolute variance (MMK), so the biggest movers surface first, and
   compute each driver's share of the total variance.
5. **Flag overspend** past a materiality threshold (e.g. |variance %| ≥ 10% AND |variance| ≥ a MMK
   floor so tiny cost-centres don't dominate). Separate timing (reverses next period) from run-rate.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; never estimate a missing budget or actual.
- **Get the sign right per line type** — an overspend on cost and a beat on revenue are both "good/bad"
  in opposite directions; a blind Actual−Budget mislabels half the P&L.
- **Variance % needs a non-zero denominator** — zero-budget lines are "unbudgeted", reported in MMK only.
- **Rank by absolute MMK, not %** — a 400% variance on a 2m MMK line is noise next to a 5% miss on 8bn.
- Apply a **materiality floor** so immaterial cost-centres don't crowd the driver list.
- State the period and that currency = MMK; note whether budget is the original or a reforecast.

## Output shape
- A variance table: company/cost-centre × (Budget, Actual, Variance MMK, Variance %, Fav/Unfav flag).
- A ranked "top drivers" list with each driver's share of total variance, overspend flags highlighted.
- KPI tiles: total group variance MMK, % vs plan, count of cost-centres over threshold.
- For a file, hand off to `excel-workbook` (variance model with conditional formatting) or
  `pdf-report`/`docx-report` for a written variance commentary.

## Worked example
> **"Are the retail companies on budget this quarter?"** City Mart total spend 41.2bn MMK vs budget
> 39.6bn → +1.6bn (+4.1%, unfavourable). Ranked drivers: Logistics cost-centre +820m (+18%, over),
> Store utilities +510m (+12%, over), Marketing −390m (under, favourable). The two overspends are 83%
> of the miss and both look run-rate, not timing. **Decision:** hold Marketing under-run as buffer,
> investigate the logistics run-rate before it compounds — route to `diagnostic-why`.

## Related
- `pnl-consolidation` — the consolidated actuals this compares against plan.
- `impact-quantification` — size the MMK effect of a flagged overspend driver.
- `excel-workbook` / `pdf-report` — deliver the variance model or written commentary.
