---
name: recipe-costing
when: on_intent
description: Recipe/BOM costing for Seasons Bakeries & Cafés — ingredient cost per item, theoretical vs actual food-cost %, and price-vs-cost / margin per menu item, so the kitchen and pricing team see which products actually make money.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks what an item costs to make, ingredient/BOM cost per unit, food-cost
  %, theoretical vs actual food cost, gross margin or contribution per menu item, or whether a
  product is priced right. Needs a recipe/BOM (item → ingredients × qty) + ingredient unit costs +
  menu selling prices; optionally actual ingredient issues/purchases and units sold for the actual
  vs theoretical gap. Produces per-item cost, food-cost %, margin, and a re-price / re-spec action.
---

# recipe-costing

Seasons makes short-shelf-life baked goods where a few kyat of butter, flour or imported chocolate per
unit decides whether a best-selling croissant is a profit engine or a loss leader. Menu prices are often
set once and forgotten while ingredient costs drift with FX and supplier moves. This skill rolls each
recipe up from its bill of materials to a true cost per item, computes food-cost % against the selling
price, and — where actual usage data exists — exposes the gap between what the recipe SAYS an item costs
(theoretical) and what the kitchen ACTUALLY spent (actual), which is where over-portioning, waste and
yield loss hide.

## The method

1. **Roll up the BOM** — per menu item, `theoretical_cost = Σ (ingredient_qty × ingredient_unit_cost)`.
   Convert units carefully (kg↔g, L↔ml, each↔pack) and apply expected **yield** (a batch of 12 loaves
   from one mix → cost per loaf = batch cost / 12).
2. **Food-cost %** — `food_cost_% = item_cost / selling_price`. Bakery/café target is typically ~25–35%;
   flag items materially above target (thin margin) and far below (possible under-pricing / quality risk).
3. **Contribution margin** — `margin_MMK = selling_price − item_cost`; `margin_% = margin_MMK /
   selling_price`. Rank items by margin_MMK × units_sold = where the profit actually comes from.
4. **Theoretical vs actual** — where ingredient issues/purchases and units-sold exist: `actual_food_cost_%
   = ingredients_consumed_MMK / sales_MMK` for the period; the gap `actual − theoretical` = yield loss +
   over-portioning + waste + theft, per item or per kitchen.
5. **Price-vs-cost sensitivity** — for flagged items, show the price (or re-spec) needed to hit target
   food-cost %, and the MMK margin recovered at current volume.

## Interpretation rules (guardrails)

- **Real numbers only; state the cost date.** Ingredient prices move with FX — every cost figure carries
  its as-of date and price source. A missing/zero ingredient cost makes the item cost UNDERSTATED → flag
  it, don't ship a falsely-cheap item.
- **Yield is not optional.** Costing a batch item without its yield/portion factor inflates or deflates
  cost wildly — if yield is missing, mark the item INDETERMINATE, don't guess a portion.
- **Theoretical vs actual needs BOTH sides.** The gap is only meaningful when consumed-ingredients AND
  sales cover the same period and items; otherwise report theoretical only.
- **Food-cost % without labour/overhead isn't full margin.** Be explicit that this is ingredient food
  cost, not fully-loaded cost — don't present food-cost margin as net profit.
- **A high food-cost % item can still be worth keeping** if it drives traffic or volume — flag it, and
  read it alongside units sold, not in isolation.

## Output shape

- **KPIs:** blended food-cost % (menu-wide) · #items over target food-cost % · total theoretical-vs-actual
  gap (MMK) for the period.
- **Tables:** per-item costing (item, BOM cost, price, food-cost %, margin MMK, margin %); worst-margin
  and best-margin items; theoretical-vs-actual gap by item/kitchen.
- **Charts:** food-cost % by item vs target line (bar); margin_MMK × volume (profit contribution) ranking.
- Hand off to `excel-workbook` (costing sheet / re-price model) or `pdf-report` for a menu-engineering
  readout, or `dashboard-pro` for a live food-cost board.

## Worked example

> **Seasons — café menu costing, as-of 2026-07-10 (butter +18% YoY on FX):**
> The signature butter croissant now costs **MMK 1,240** to make (BOM, yield 20/batch) against a MMK
> 3,000 price → food-cost 41% vs the 30% target — margin squeezed by the butter move. It's the #2 seller,
> so it still contributes the most MMK, but at a thin rate. Meanwhile a plain sandwich loaf sits at 22%
> food-cost (under-priced). Theoretical vs actual across the production kitchen shows a **+4.1pt gap**
> (actual 34% vs theoretical 29.9%) → ~MMK 5.6M of unexplained ingredient consumption last month, mostly
> on cream-filled lines (over-portioning suspected).
> **Action:** lift the croissant to MMK 3,300 (or trim the butter spec 5%) to restore ~30% food-cost;
> investigate cream-line portioning to close the 4.1pt actual gap; hold the loaf price (traffic driver).

## Related

- `wastage-analysis` (skill) — the waste/over-production that widens the theoretical-vs-actual gap.
- `daypart-sales` (skill) — volume by item/time to weight which margins matter most.
- `data-quality-audit` (skill) — verify BOM completeness, unit conversions and ingredient-cost freshness first.
