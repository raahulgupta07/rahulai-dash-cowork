---
name: payroll-analysis
when: on_intent
description: Payroll cost analysis for City Holdings HR — cost by company/grade, overtime, cost-to-revenue ratio, and productivity per head across ~8,000 staff. Turns the payroll run into a workforce-cost decision.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about payroll cost, labour cost by company/grade, overtime spend,
  cost-to-revenue or labour ratio, or productivity/revenue per head. Data needed: a payroll ledger
  (employee/company/grade, base pay, overtime, allowances, period) + headcount + (optional) revenue
  by unit. Output: cost breakdowns, overtime hotspots, labour ratios, and productivity — PII-safe.
---

# payroll-analysis

Payroll is City Holdings' largest controllable cost across its ~8,000 staff, and the group average
hides which company, grade, and overtime line is driving it. This skill reads the payroll ledger with
headcount and revenue to show where labour cost concentrates, where overtime is quietly replacing
headcount, and how much revenue each head returns — so cost action lands on the right unit instead of
a blunt group-wide freeze.

## The method

1. **Cost by company + grade.** Sum total cost (base + overtime + allowances + employer on-costs) per
   company and grade band; `grade_share_% = grade_cost / company_cost`. State what's in "total cost".
2. **Overtime intensity.** `overtime_% = overtime_pay / base_pay × 100` per unit. Sustained high OT is
   either a demand spike or hidden under-staffing — flag units well above the group ratio.
3. **Cost-to-revenue (labour ratio).** `labour_ratio_% = total_labour_cost / revenue × 100` per unit
   where revenue exists. This is the efficiency line — compare like units (a logistics depot vs a mall
   back-office are not comparable; group within function).
4. **Productivity per head.** `revenue_per_head = revenue / avg_headcount` and, where output data
   exists, `cost_per_unit_output` (e.g. MMK payroll per delivery, per leased sqm). Pair with the labour
   ratio so a low ratio backed by low output is not mistaken for efficiency.
5. **Rank + attribute.** Rank units by labour ratio and by overtime %; name the outliers and whether
   the driver is base cost, OT, or thin revenue.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never show an individual's pay or a slice small enough to identify
  one person; suppress groups below a threshold (e.g. < 5 heads) and state the suppression.
- **Real numbers only.** Never impute revenue or on-costs to complete a ratio; if revenue is NULL for a
  unit, report cost and OT and mark the ratio "n/a".
- **Consistent period + basis.** Monthly vs annualised, gross vs fully-loaded — state it once and hold
  it; a mixed basis makes ratios meaningless.
- **Part-period pay.** A mid-period joiner/leaver has partial pay — pro-rate against avg_headcount, not
  a full-period head, for per-head figures.
- **Compare within function.** Labour ratios only mean something between comparable units.
- **NULL company/grade never wins.** Unmapped payroll is a data gap, excluded from rankings.

## Output shape

- **KPIs:** total payroll (MMK), overtime %, group labour ratio %, revenue per head.
- **Tables:** cost by company/grade · overtime % by unit (ranked) · labour ratio + revenue/head by unit.
- **So-what:** the unit whose cost is OT-driven vs revenue-thin, and the specific lever (convert OT to
  headcount / rebalance) with the MMK at stake.
- Hand off to `dashboard-pro` for the cost breakdown, `excel-workbook` for the grade-level ledger.

## Worked example

> **City Holdings HR — payroll, Q2, ~8,000 staff.**
> Total payroll MMK 9.6bn/qtr. Logistics Last-Mile: **overtime 31% of base** vs group 9% — three
> months running. Its labour ratio is 22% on revenue/head of MMK 4.1m (group 18%). The OT ≈ the cost
> of ~14 full-time drivers. **Decision:** convert sustained OT in Last-Mile to ~12 permanent heads —
> cuts the OT premium, lifts revenue/head as utilisation normalises, and lowers the unit's labour ratio
> toward group without touching pay elsewhere. (Grades < 5 heads suppressed.)

## Related

- `headcount-attrition` (skill) — the headcount and churn behind the cost.
- `fleet-utilization` (skill) — for logistics, pairs driver cost with vehicle productivity.
- `dashboard-pro` (skill) — renders the cost-by-company/grade breakdown.
