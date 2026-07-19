---
name: contribution-margin
when: on_intent
description: Contribution-margin analysis for City Holdings — split cost into variable vs fixed, compute contribution per unit and in total, then break-even volume and margin of safety. Cost/management-accounting routine for "what's our break-even", "how much of each sale covers fixed cost", and pricing/volume decisions.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about contribution margin, variable vs fixed cost, break-even point/volume/
  revenue, margin of safety, operating leverage, or "how many units to cover our costs". Needs price/revenue,
  variable cost per unit and total fixed cost. All MMK. Produces contribution per unit and %, break-even
  units and revenue, and margin of safety.
---

# contribution-margin

Every City Holdings sale first has to cover its own variable cost; what's left — the contribution — pays
down fixed cost and then becomes profit. Getting the variable/fixed split right tells you the break-even,
how safe today's volume is, and whether a price cut or a volume push actually helps. This is the engine
behind pricing, promo and capacity decisions.

## The method
1. **Split cost variable vs fixed.** Variable moves with volume (COGS, ingredients, packaging, commission,
   delivery-per-order); fixed doesn't within the relevant range (rent, salaried staff, depreciation). State
   the split — a mis-classified cost breaks every downstream number.
2. **Contribution per unit** = price − variable cost per unit. **Contribution margin %** = contribution ÷ price.
3. **Total contribution** = contribution/unit × units (or revenue × CM%). This, not gross profit, is what
   covers fixed cost.
4. **Break-even units** = fixed cost ÷ contribution per unit. **Break-even revenue** = fixed cost ÷ CM%.
5. **Margin of safety** = (actual − break-even) ÷ actual — how far volume can fall before a loss.
6. **Operating leverage** = total contribution ÷ operating profit — high leverage (F&B, heavy fixed) means
   profit swings hard with volume; use it to read risk.

## Interpretation rules (guardrails)
- Real numbers only; never invent a fixed cost or a variable rate. Label any assumed split.
- **The variable/fixed split is the whole analysis** — state it explicitly; a "fixed" cost that actually
  steps with volume must be stepped, not held flat beyond its relevant range.
- Break-even assumes a constant sales mix — for multi-product, use blended CM% and say so; don't imply one
  product's break-even is the group's.
- **Don't confuse contribution with net profit** — a positive contribution can still be a loss after fixed cost.
- A price cut lifts profit only if the extra volume × new contribution beats the lost margin — show the math.
- Currency = MMK; state the period and the relevant volume range the fixed costs hold over.

## Output shape
- Contribution per unit + CM% (per product and blended), total contribution vs fixed cost.
- Break-even units + revenue, margin of safety %, operating leverage.
- A break-even chart (cost/revenue vs volume) and a price/volume sensitivity strip.
- KPI tiles: blended CM%, break-even revenue, margin of safety %. For a file, hand off to `excel-workbook`.

## Worked example
> **"What's break-even for the Seasons café format?"** Price 4,200 MMK/cover, variable 1,680 (ingredients +
> packaging + card fee) → contribution 2,520/cover, CM% 60%. Fixed cost 18.9m MMK/month → break-even 7,500
> covers (≈ 45.0m MMK revenue). Running 9,800 covers → margin of safety 23% and operating leverage 4.3×.
> **Decision:** high leverage + 23% safety means a 10% footfall dip cuts profit ~43% — protect volume before
> cutting price; a proposed 5% discount needs +9% covers just to hold profit. Feed to `unit-economics`.

## Related
- `unit-economics` — per-unit revenue/cost/margin this builds the break-even from.
- `product-profitability` — contribution by SKU that rolls up into this.
- `what-if-scenario` — flex price/volume/fixed cost to test break-even sensitivity.
