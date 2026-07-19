---
name: wastage-analysis
when: on_intent
description: Production and shelf wastage for Seasons perishables — waste % by item / store / daypart, over-production vs demand, and shrink cost in MMK, so the kitchen bakes to demand and stores stop dumping unsold short-shelf-life goods.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about waste/wastage/shrink, unsold or dumped product, over-production,
  waste % by item / store / daypart, end-of-day markdown or bin quantities, or the MMK cost of what
  got thrown away. Needs produced/received qty + sold qty (or waste/dump logs) per item×store×period,
  and unit cost. Produces waste % and MMK shrink by item/store/daypart, an over-production diagnosis,
  and a bake-plan / ordering action.
---

# wastage-analysis

Seasons sells short-shelf-life goods, so anything baked or delivered and not sold by close is written
off — waste is a direct, daily hit to margin that compounds across the café and retail estate. High
waste usually isn't spoilage; it's **over-production**: baking or ordering to a round number or to
yesterday's gut feel instead of to today's demand curve. This skill measures waste precisely — as a
percentage of what was produced and as MMK shrink — slices it by item, store and daypart, separates
over-production from genuine spoilage, and feeds a tighter bake/order plan.

## The method

1. **Waste % per item×store×period** — `waste_% = wasted_units / produced_units` (or `received_units`
   for delivered-in goods). Also `sell_through_% = sold / produced = 1 − waste_%`. Use the actual dump/
   markdown log where it exists; only fall back to `produced − sold` when no waste log is kept (and say so).
2. **Shrink cost (MMK)** — `wasted_units × unit_cost` (production/landed cost, not retail — you didn't
   lose the sale price, you lost the cost). Roll up by item, store, daypart, and total.
3. **Over-production vs demand** — compare `produced` to realised `demand` (sold + observed stockout-lost
   demand). Persistent `produced > sold` on the same item×store×daypart = a bake-plan set above demand,
   not random spoilage.
4. **Daypart waste** — split waste by daypart (see `daypart-sales`); late-day over-baking is the classic
   pattern — a morning batch sized for all-day sells out by noon while an afternoon batch dies on the shelf.
5. **Rank the fixable** — sort by MMK shrink × frequency. A high waste-% on a tiny-volume item matters
   less than a modest % on the flagship croissant. Target the MMK, not the percentage.

## Interpretation rules (guardrails)

- **Real numbers only; state the period and the source.** Distinguish LOGGED waste (a dump/markdown
  record) from INFERRED waste (`produced − sold`) — inferred waste conflates theft, miscount and transfers
  with true waste, so label it and treat it as an upper bound.
- **Cost, not retail.** Shrink is valued at cost; never inflate the loss with the selling price.
- **Waste % needs a real denominator.** If `produced`/`received` is missing or zero, the % is undefined —
  mark INDETERMINATE rather than dividing by a guess.
- **Over-production ≠ spoilage ≠ shrinkage.** Separate them: over-production is a planning fix (bake less),
  spoilage is a handling/cold-chain fix, unexplained shrink is a control/count fix. Don't lump them.
- **Zero recorded waste is suspicious, not perfect.** A store logging 0 waste every day usually isn't
  logging — flag it as a data gap.

## Output shape

- **KPIs:** chain waste % · total MMK shrink for the period · worst item and worst store by MMK.
- **Tables:** waste by item (produced, sold, waste %, MMK); waste by store; waste by daypart; top
  over-production offenders (item×store×daypart with persistent produced>sold).
- **Charts:** MMK shrink by store (bar); waste % by daypart (bar); produced-vs-sold gap for top items.
- Hand off to `excel-workbook` (waste tracker / bake-plan model) or `dashboard-pro` (daily waste board),
  or `pdf-report` for a weekly shrink readout to ops.

## Worked example

> **Seasons — waste review, week of 2026-07-06, 18 cafés + production kitchen:**
> Chain waste 11.4% of production, **MMK 9.8M shrink** for the week. Croissants alone = MMK 2.3M (waste
> 14%), concentrated in the **afternoon daypart** — the 06:00 batch is sized for all-day but sells out by
> 12:30, and a 14:00 re-bake of 40/store dies on the shelf (sell-through 55%). Two stores log 0 waste all
> week (data gap — flagged, not praised). Inferred waste at 3 stores exceeds logged waste by ~8% (possible
> miscount/transfer — marked as upper bound).
> **Action:** cut the afternoon croissant re-bake from 40 to ~22/store (matches realised 14:00–close
> demand) → ~MMK 1.4M/wk recovered; fix waste logging at the 2 zero-log stores before trusting their numbers.

## Related

- `recipe-costing` (skill) — waste is the biggest driver of the actual-vs-theoretical food-cost gap.
- `daypart-sales` (skill) — the demand-by-hour curve you size the bake plan against.
- `batch-expiry` (skill) — for goods with a printed shelf-life, expiry write-off feeds the same shrink number.
