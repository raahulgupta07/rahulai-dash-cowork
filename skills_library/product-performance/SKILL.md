---
name: product-performance
when: on_intent
description: Rank City Holdings own-brand products by sales, margin and target attainment for a period — which SKUs beat plan, which drag, and where the money and margin actually come from. Built for own-brand/Seasons R&D and merchandising reviews. Pick it for "how is product X doing", "top/bottom products", "vs target", "product scorecard".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks how products are performing, to rank products by
  sales/margin/growth, or to compare actuals vs a target/plan. Needs product-level sales
  (product, revenue MMK and/or units, over a period; optional cost/margin, target, prior
  period). Produces a ranked product scorecard with attainment vs target and a keep/push/fix call.
---

# product-performance

A product portfolio is never flat — a handful of own-brand lines carry the revenue and margin while others limp along below plan. This skill scores each City Holdings product on sales, margin and target attainment over a stated period so R&D and merchandising see, in one table, which lines to push, which to fix, and which are quietly missing plan. It is the routine that turns a raw sales export into a decision-ready product review.

## The method
1. **Fix the period and the measures.** Usually net revenue (MMK) over a trailing quarter or vs a plan window; carry units too. State the period — a 4-week read misjudges a seasonal Seasons line.
2. **Aggregate per product.** `SUM(revenue_mmk)`, `SUM(units)`, `SUM(revenue-cost)` `GROUP BY product`; derive **gross margin % = (revenue − cost) ÷ revenue × 100** and **revenue rank**.
3. **Attainment vs target.** `attainment % = actual_revenue ÷ target_revenue × 100`; flag `< 90%` = behind, `90–110%` = on-plan, `> 110%` = ahead. Do the same for margin target when supplied.
4. **Growth.** `growth % = (this_period − prior_period) ÷ prior_period × 100` per product; separate a growing low base from a declining leader.
5. **Contribution & concentration.** Each product's **revenue share % = product_revenue ÷ total_revenue** and cumulative share — surface how few products make most of the money (hand the 80/20 to `pareto-8020`).

## Interpretation rules (guardrails)
- **Real numbers only, in MMK.** No fabricated revenue, cost, or target. If cost is missing, report revenue/units and say margin is unavailable — don't infer a margin.
- **State the period and the comparison base.** "vs target" and "vs last quarter" are different verdicts; label which.
- **Sales without margin misleads.** A top-revenue line on thin margin can earn less than a mid-revenue high-margin one — always show both, rank on the one the question asks for.
- **Attainment needs a real target.** No plan number → report actuals only; never invent a target to compute attainment.
- **Small base, big %.** A product up 300% off 40 units is a signal, not a hero — show absolute MMK alongside every growth %.

## Output shape
- **Headline:** period, total revenue (MMK), % of products at/above plan.
- **Scorecard table:** product · revenue (MMK) · units · gross margin % · target · attainment % · growth % · revenue share % · rank.
- **Watchlists:** ahead-of-plan (push), behind-plan (fix), margin-eroding leaders.
- **So-what:** the keep/push/fix call per group. Hand off to `dashboard-pro` for an interactive scorecard, or `excel-workbook` / `pdf-report` for the review pack.

## Worked example
> **Seasons own-brand snacks, Q2, 34 SKUs, target MMK 1,200,000,000.**
> Actual revenue **MMK 1,050,000,000 → attainment 87.5% (behind)**. Two lines carry it: *Seasons Roasted Cashew* MMK 210M @ 41% margin (attainment 128%, push) and *Seasons Corn Crisp* MMK 165M @ 38%. Drag = *Seasons Veggie Straw* MMK 22M, attainment 44%, margin sliding 33%→27%.
> **Decision:** push cashew and corn-crisp facings, put veggie-straw on a fix-or-kill review (cross-check `product-lifecycle` before delisting), and protect margin on the leaders via `product-profitability`.

## Related
- `product-profitability` — full cost-to-serve margin behind the revenue rank here.
- `sku-velocity-abc` — velocity/ABC class of the same products for range decisions.
- `pareto-8020` — the 80/20 revenue-concentration engine this hands the cumulative share to.
