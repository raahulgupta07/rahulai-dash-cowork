---
name: capex-planning
when: on_intent
description: FP&A capex plan & tracking for City Holdings — plan capital projects, phase spend across periods, track budget vs actual spend, and compute payback and ROI per project. Pick this when someone asks "plan capex", "how's capex tracking vs budget", "what's the payback on this project", or "phase the capital plan".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to plan capital expenditure, track capex budget vs actual/committed, or evaluate a
  project's payback/ROI. Needs the project list with budgets and phasing, capex actuals/commitments by project +
  period, and each project's expected annual benefit/cash flow (MMK). Produces a phased capex plan, a budget-vs-spend
  tracker, and payback/ROI per project.
---

# capex-planning

Capex is where City Holdings bets its cash on the future — new City Mart stores, Seasons kitchens, distribution
vehicles, pharmacy fit-outs, property builds. A capex plan phases each project's spend across the months it actually
happens, tracks it against budget and commitments as it lands, and ranks projects on payback and ROI — so the group
funds the stores that pay back in 30 months before the ones that take 60, and never wakes up over-committed on cash.

## The method
1. **List projects with budget and phasing.** Per project: total budget, start/end months, and the spend curve
   (rarely even — a store fit-out is back-loaded to opening). Phase = budget spread across the months it's incurred.
2. **Track three columns as it happens.** Budget vs Committed (POs raised) vs Actual (invoiced/paid), per project per
   period. Committed matters — an under-spend that's fully committed is not real savings.
3. **Compute variance and phasing drift.** Spend variance = Actual − phased Budget-to-date. Separate genuine
   under/over-spend from timing slippage (a project delayed a quarter shows an in-period under-spend that isn't a saving).
4. **Payback per project.** `payback (months) = capex / monthly incremental cash flow`. Use incremental net cash the
   project generates, not accounting profit.
5. **ROI / return per project.** `ROI% = (annual incremental benefit − annual depreciation/running cost) / capex`, or NPV/IRR
   at the group hurdle rate for larger projects. Rank the portfolio by payback and ROI.
6. **Roll up** to a group capex plan vs budget, with commitment coverage and cash-out phasing per period.

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a project cost or benefit. State period & currency (MMK).
- **Track committed, not just actual** — cash is committed at PO, not at payment; an "under-spend" fully on PO is spent.
- **Timing ≠ saving** — a slipped project reduces in-period spend without reducing total cost; separate slippage from real under-runs.
- Payback uses incremental CASH flow, not profit (depreciation is non-cash); state the assumption behind the benefit.
- Don't rank projects on ROI alone — a high-ROI tiny project can't substitute for a strategic store; show payback and MMK size together.

## Output shape
- A phased capex plan per project: budget × month curve, with group cash-out by period.
- A tracker table: project × (Budget, Committed, Actual, Variance, % complete, phasing drift flag).
- Payback/ROI ranking: project × capex MMK × payback months × ROI% × NPV, sorted by payback.
- For a file, hand off to `excel-workbook` (capex model + project appraisal tabs) or `pdf-report` for the capital plan.

## Worked example
> **"How's retail capex tracking, and what's the payback on the new Ocean store?"** Retail capex budget 6.4bn MMK YTD,
> committed 6.1bn, actual 4.9bn → looks 1.5bn under, but 1.2bn of that is committed (two fit-outs slipping to next quarter) —
> real under-spend only 0.3bn. New Ocean store: capex 820m MMK, incremental net cash ~38m MMK/mo → **payback ~22 months, ROI
> ~34%** against a 30-month group threshold. **Decision:** the store clears the hurdle comfortably; report the capex "saving"
> as timing not savings, and hold the cash for the slipped fit-outs — carry the phasing into `cashflow-forecast`.

## Related
- `cashflow-forecast` — the capex cash-out phasing feeds the group cash outlook.
- `what-if-scenario` — flex project timing/benefit into upside/downside capital cases.
- `working-capital` — capex draws on the same cash the working-capital cycle needs.
