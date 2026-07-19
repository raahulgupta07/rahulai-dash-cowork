---
name: labour-cost-planning
when: on_intent
description: Labour-cost plan-vs-actual for City Holdings' ~8,000 staff — cost by company and grade, overtime, labour-to-revenue ratio and productivity, with variances explained. Payroll-finance routine for "where is our labour cost running over plan" and "which units are over/under-staffed for their sales".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about labour/payroll cost plan vs actual, overtime, labour-cost-to-revenue,
  cost per head/FTE, staff productivity, or over/under-staffing by company or grade. Needs payroll cost +
  headcount/hours by company and grade (and revenue for ratios). All MMK. Produces a plan-vs-actual labour
  bridge, overtime and labour-to-revenue ratios, productivity, and variance by cause.
---

# labour-cost-planning

Labour is City Holdings' largest controllable cost after COGS and its easiest to overrun quietly — a few
grades over establishment, creeping overtime, staffing that hasn't tracked sales. This skill compares plan
to actual by company and grade, isolates rate vs volume vs overtime variance, and ties labour to revenue and
output so over- and under-staffing surface before they become a margin problem.

## The method
1. **Actual vs plan.** Compare actual labour cost to budget by company and grade for the period; total
   variance MMK and %. A favourable variance from unfilled vacancies is not a saving if service suffers — flag it.
2. **Decompose the variance.** Split into **rate** (Δ cost per head × heads), **volume/headcount** (Δ heads ×
   planned rate) and **overtime/premium** (OT hours × premium rate). Don't lump all of it as "over budget".
3. **Overtime ratio** = OT cost ÷ base labour cost per unit — sustained high OT is cheaper-than-hiring only up
   to a point; above ~15–20% it usually signals under-establishment, not flexibility.
4. **Labour-to-revenue** = labour cost ÷ revenue per company/format — the core efficiency ratio; compare
   like-for-like (hyper vs convenience vs F&B carry different natural ratios).
5. **Productivity** = revenue (or units/covers/drops) ÷ FTE or ÷ labour-hour — the output side; a low
   labour-to-revenue with falling productivity is under-staffing, not efficiency.
6. **Establishment check:** actual heads vs approved establishment by grade — surface over-establishment and
   grade drift (senior grades filling junior roles).

## Interpretation rules (guardrails)
- Real numbers only; never invent a headcount, rate or OT figure. Annualise/pro-rate consistently and say so.
- **Separate rate from volume from overtime** in any labour variance — more cost from more heads is not wage inflation.
- Compare labour-to-revenue only within like formats; **never** benchmark a café against a warehouse as if equal.
- A "saving" from vacancies or deferred hiring is a coverage risk, not efficiency — label it.
- **PII care:** report at company/grade level; aggregate and **suppress any group with fewer than 5 staff** and
  never expose individual salaries in a planning view.
- Currency = MMK; state the period and whether figures are fully-loaded (incl. benefits/statutory) or base only.

## Output shape
- A plan-vs-actual labour bridge by company/grade, split rate / headcount / overtime.
- Ratios: labour-to-revenue %, overtime %, cost per FTE, productivity (revenue or units per FTE).
- An establishment table (approved vs actual heads by grade) with over/under flags.
- KPI tiles: total labour variance MMK, blended labour-to-revenue %, OT %, productivity trend. Hand off to
  `excel-workbook` (labour model) or `pdf-report`.

## Worked example
> **"Where is labour running over plan?"** Group labour actual 14.2bn vs plan 13.4bn MMK (+6.0%). Bridge:
> rate +0.2bn (in line), headcount +0.1bn, **overtime +0.5bn** — concentrated in two F&B outlets running 24%
> OT against unfilled cook vacancies (OT premium costs more than the missing hires). Retail labour-to-revenue
> 7.1% (on plan); the two F&B sites at 31% with flat productivity = under-established, not busy. **Decision:**
> fill the vacancies to convert OT premium to base (saves ~0.3bn MMK/yr) and cap OT approval. Feed to
> `payroll-analysis` and `headcount-attrition`.

## Related
- `payroll-analysis` — the detailed payroll register (earnings/deductions/statutory) behind these totals.
- `headcount-attrition` — vacancies and turnover driving the overtime and establishment gaps.
- `compensation-benchmark` — whether the per-head rates driving cost are at market.
