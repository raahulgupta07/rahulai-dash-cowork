---
name: sku-velocity-abc
when: on_intent
description: SKU velocity + ABC/Pareto classification for retail — rank SKUs by sales/units, class them A/B/C, flag fast movers, slow movers and dead stock so buyers see which SKUs drive 80% of sales at City Mart / Ocean. Pick it for "fast/slow movers", "dead stock", "which SKUs matter", "ABC analysis".
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks which SKUs drive most sales, to find fast/slow movers or dead
  stock, to rationalise range, or for an ABC/XYZ classification. Needs SKU-level sales
  (sku, units and/or value, over a period; optional on-hand stock, store). Produces an
  A/B/C-classed velocity table with a range-management recommendation.
---

# sku-velocity-abc

A grocer's assortment is never uniform: a small set of SKUs earns most of the money while a long tail barely turns. Velocity + ABC classification separates the vital few from the trivial many and exposes dead stock choking shelf space and cash. For City Holdings' retail estate — tens of thousands of SKUs across four banners — knowing each SKU's class is the backbone of range reviews, replenishment tiers and delisting decisions.

## The method
1. **Pick the value column and period.** Usually net sales value (MMK) over a trailing 8-13 weeks; units too for velocity. State the period — a 4-week window misjudges seasonal SKUs.
2. **Velocity per SKU.** `SUM(units)` and `SUM(net_value)` `GROUP BY sku`, plus units/week = units ÷ weeks-in-period for a rate that survives period changes.
3. **ABC (Pareto) classification.** Sort SKUs descending by net value, compute cumulative % of total. Class **A** = SKUs up to 80% cumulative, **B** = 80-95%, **C** = 95-100%. (Delegate the cumulative math to `pareto-8020` when available — same sort-and-cumulate logic.)
4. **Movement flags** off the velocity rate: **fast mover** (top quintile units/week), **slow mover** (bottom quintile with sales > 0), **dead stock** = zero units sold in the period AND on-hand > 0 (cash frozen on the shelf).
5. **Guard the mix.** Compute per SKU: units, net value, value share %, cumulative %, class, units/week, weeks-of-cover (on-hand ÷ units/week) when stock is available.

## Interpretation rules (guardrails)
- **Real sold units only.** Exclude returns/voids and NULL/blank SKU rows from the ranking; net returns out of units before classing so a heavily-returned SKU doesn't read as an A.
- **Value AND velocity, not one alone.** A high-value SKU selling 2 units/month is a slow A; a cheap SKU selling 400/week is a fast C. Report both so the buyer sees margin-per-facing, not just rank.
- **Dead stock needs both conditions.** Zero sales alone can mean out-of-stock — require on-hand > 0 to call it dead. If stock data is missing, label it "no sales in period", not "dead".
- **Minimum period.** Use >=8 weeks; state it. Class letters shift with the window — a seasonal SKU is C in the off-season, A in-season.
- **Don't delist an A's complement.** A slow SKU that anchors baskets (check `market-basket`) may earn its place — velocity is necessary, not sufficient, for delisting.

## Output shape
- **ABC summary:** count and value share of A / B / C classes (e.g. "A = 18% of SKUs, 80% of value").
- **SKU table:** sku · units · net value (MMK) · value share % · cum % · class · units/week · weeks-of-cover · flag.
- **Watchlists:** top fast movers, slow-mover review list, dead-stock list with tied-up value.
- **So-what:** range actions. Hand off to `dashboard-pro` for an interactive Pareto/velocity view, or `excel-workbook` / `pdf-report` for the range-review pack.

## Worked example
> **City Mart, ambient grocery, trailing 13 weeks, 6,400 SKUs.**
> **A = 1,140 SKUs (18%) → 80% of MMK sales**; C = 3,600 SKUs (56%) → 5% of sales. Dead stock: **214 SKUs, 0 units sold, ~MMK 96 million on hand** (imported specialty sauces, gift tins).
> **Decision:** protect availability on the 1,140 A-SKUs (tighten replenishment, never out-of-stock), clear the 214 dead SKUs via `markdown-optimization`, and put the slow-mover C-tail on a delist review — but first cross-check `market-basket` so any basket-anchoring slow SKU is kept.

## Related
- `pareto-8020` — the underlying 80/20 cumulative-share engine this builds on.
- `markdown-optimization` — clear the dead stock this flags.
- `market-basket` — protect slow SKUs that anchor baskets before delisting.
