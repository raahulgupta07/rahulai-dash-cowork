---
name: headcount-planning
when: on_intent
description: FP&A headcount & people-cost plan for City Holdings — plan headcount and fully-loaded people cost by company and department, model hire ramps and attrition, and compute cost per head. Pick this when someone asks "plan headcount", "what's the people-cost budget", "model the hiring plan", or "cost the new roles".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to plan headcount or people cost by company/department, model a hiring ramp, or
  compute cost per head. Needs current headcount and payroll actuals by company + department + month, plus planned
  hires/exits and rates (salary, on-costs) in MMK. Produces a month-by-month headcount roll-forward, a people-cost
  plan, and cost-per-head by unit.
---

# headcount-planning

People are City Holdings' largest controllable cost across ~8,000 staff — store crews, pharmacists, kitchen and
distribution teams, plus head office. Headcount planning rolls the workforce forward month by month (opening + hires −
exits = closing) and costs it fully loaded, so the group knows both how many people it will have and what they cost,
per company and department — and can see before it happens when a hiring ramp outruns the revenue that pays for it.

## The method
1. **Roll headcount forward.** Per company × department × month: `closing = opening + hires − exits`. Hires land on their
   start month (respect the ramp — a role opened in Mar staffed in May costs from May, not Mar).
2. **Apply attrition.** Model exits from actual attrition run-rate (`monthly attrition% = exits / avg headcount`), or use
   named leavers where known. Backfills are their own hires, dated.
3. **Cost fully loaded.** People cost = headcount × (base salary + on-costs). On-costs = SSB/social security, bonus accrual,
   allowances, overtime — never plan on bare base salary. Prorate joiners/leavers for partial months.
4. **Compute cost per head.** `cost/head = total people cost / avg headcount` per company/department — the comparability
   metric across units (a store crew head ≠ a head-office head; compare within like-for-like).
5. **Tie to the driver plan.** Store/outlet crews scale with the store count from `driver-based-planning`; head office is
   a step function, not a per-store rate. Sanity-check people cost as a % of revenue per company.
6. **Roll up** to department, company, group, keeping hires/exits/net visible each period.

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a salary or a headcount. State period & currency (MMK).
- **Always fully loaded** — a plan on base salary alone understates people cost by the on-cost %; state the on-cost basis.
- Distinguish headcount (persons) from FTE (part-time crews) — retail/F&B run heavy part-time; plan the one the cost is on.
- Prorate partial months for joiners and leavers; a mid-month hire is not a full month of cost.
- Cost/head is only comparable within like roles — don't rank a distribution depot against head office on it.

## Output shape
- A headcount roll-forward per company/department: opening | hires | exits | closing, by month.
- A people-cost plan (fully loaded) per unit and group, with cost/head and people-cost-% of revenue.
- KPI tiles: group closing headcount, FY people cost MMK, avg cost/head, net adds.
- For a file, hand off to `excel-workbook` (headcount model with a hires tab) or `pdf-report` for the workforce plan.

## Worked example
> **"Plan City Mart retail headcount for H2 with the 4 new stores."** Opening 2,140 heads; plan +180 hires (45/store,
> ramped over the store opening months), −95 exits at the 4.4%/quarter run-rate → closing 2,225. Fully-loaded cost at
> 620k MMK/head/mo (base 470k + 32% on-costs) → H2 people cost **8.35bn MMK**, people-cost 9.7% of retail revenue (vs 9.2%
> prior — the ramp lands ahead of the new-store sales). **Decision:** stagger two of the store crews one month later to keep
> people-cost-% under 9.5% until the stores turn over — feed the revised store dates back to `driver-based-planning`.

## Related
- `driver-based-planning` — supplies the store/outlet counts that scale crew headcount.
- `payroll-analysis` — the actual payroll detail the plan is based on.
- `headcount-attrition` — model the exit/attrition rate that drives the roll-forward.
