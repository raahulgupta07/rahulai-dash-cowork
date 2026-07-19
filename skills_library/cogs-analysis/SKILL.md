---
name: cogs-analysis
when: on_intent
description: Break down City Holdings' cost of goods sold — by supplier, category and unit — track unit-cost trend over time and locate margin leakage (shrinkage, discounts, price creep). Pick this when someone asks "what's driving our costs", "COGS breakdown", "unit cost trend", or "where are we losing margin".
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks to break down cost of goods sold, find cost drivers by supplier or
  category, track unit cost over time, or locate margin leakage. Needs line-item purchase/COGS data
  with supplier, category, units and cost (and ideally selling price for margin). All MMK. Produces a
  COGS decomposition, unit-cost trend, driver ranking and a margin-leakage list.
---

# cogs-analysis

For a retail and distribution group, COGS is the biggest number on the P&L and the biggest margin
lever. When margin slips (see `margin-bridge`), this skill chases the "cost effect" to its source —
which supplier raised prices, which category's unit cost is creeping, and where margin leaks between
the intended and the realised sale (shrinkage, over-discounting, freight).

## The method
1. **Decompose COGS.** `SUM(cost)` grouped by category, then supplier within category, for the period.
   Show each slice's share of total COGS so the material ones surface (Pareto — most COGS sits in a few).
2. **Unit cost = cost / units** per product or category, tracked period over period. A rising unit cost
   at flat volume is real cost inflation; separate it from a volume-driven total-cost rise.
3. **Rank cost drivers.** Order categories/suppliers by absolute MMK change in cost vs the prior period,
   and split each into a price component (Δ unit cost × units) and a volume component (Δ units × cost).
4. **Find margin leakage.** Compare intended margin (list price − standard cost) to realised margin
   (actual receipts − actual cost). The gap = discounts + shrinkage/wastage (esp. Seasons bakery / fresh)
   + freight/landed-cost creep + supplier price variances. Attribute the gap by cause where data allows.
5. **Supplier concentration.** Flag categories where one supplier is a large share of cost — a
   single-source price rise (e.g. Pahtama-distributed FMCG) hits margin with no fallback.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; never invent a supplier cost or a standard cost.
- **Separate price from volume** in any cost change — a bigger COGS from selling more is not cost inflation.
- **Unit cost needs a minimum unit base** (e.g. units ≥ 30) before it's trustworthy; thin SKUs → "other".
- **Leakage = intended margin − realised margin**, attributed to cause; don't lump all of it as "discount".
- Weight category/supplier unit costs by volume; **never simple-average** unit costs to a group number.
- Perishable categories (bakery/fresh) carry legitimate wastage — label it, don't treat all shrink as loss.
- State the period and that currency = MMK; note standard-cost vs actual-cost basis.

## Output shape
- A COGS breakdown: category → supplier with MMK, % of total, and prior-period Δ (price vs volume split).
- A unit-cost trend chart per key category over the periods.
- A ranked driver list and a margin-leakage table (intended vs realised margin, by cause).
- KPI tiles: total COGS, blended unit-cost change %, total leakage MMK, top-supplier concentration %.
- For a file, hand off to `excel-workbook` (cost model + leakage schedule) or `pdf-report`/`docx-report`.

## Worked example
> **"Where are we losing margin in the bakery and grocery lines?"** COGS 139bn MMK; top 6 categories =
> 78% (Pareto). Flour/ingredients unit cost +5.1% at flat volume → +1.8bn price-driven, the top driver,
> one supplier = 64% of that category. Realised vs intended margin gap on Seasons bakery = 2.3bn: 1.4bn
> discounts (end-of-day markdowns), 0.9bn wastage. **Decision:** re-tender the ingredient supplier and
> tighten end-of-day markdown rules; the two together recover ~1.5bn MMK. Feed the price driver back to
> `margin-bridge`.

## Related
- `margin-bridge` — this skill sources the cost effect it decomposes.
- `working-capital` — inventory/DIO context for the COGS and stock behind leakage.
- `pareto-8020` / `excel-workbook` — concentrate on the vital-few drivers and deliver the model.
