---
name: store-comparison
when: on_intent
description: Like-for-like store benchmarking for retail — rank and compare City Mart / Ocean / Marketplace / City Express stores on sales/sqm, basket size, conversion and growth, and explain why a store over/under-performs. Pick it for "best/worst store", "why is store X down", "sales per sqm", "store ranking".
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks to compare stores, rank branches, benchmark on sales/sqm or
  basket size, or diagnose why a store under/over-performs. Needs store-level sales (store,
  net_value, txns, period) plus store attributes (sqm, banner, format, open_date). Produces a
  normalised store league table with a driver breakdown.
---

# store-comparison

City Holdings runs four retail banners across very different footprints — a 6,000 sqm Ocean hypermarket cannot be judged by the same absolute sales as a 90 sqm City Express. Fair benchmarking normalises for size, format and maturity, then decomposes each store's performance into the levers a manager actually controls: traffic, conversion, basket size and mix. That turns "Store 12 is down" into "Store 12's conversion is fine but basket size fell 8% — check promo compliance".

## The method
1. **Set a comparable cohort.** Compare like-for-like: same banner/format, and exclude stores open < 12 months (immature ramp) or refitting. State the cohort — never rank a hypermarket against a convenience store on raw sales.
2. **Normalise the headline.** Compute **sales per sqm** = net_value ÷ selling_area, the primary size-fair metric. Add sales per store and per staff if available.
3. **Decompose the drivers** per store:
   - basket size (avg transaction value) = net_value ÷ transactions
   - transactions (traffic proxy; true conversion needs footfall → `footfall-conversion`)
   - units per basket and avg unit price (to split "fewer items" from "cheaper items")
4. **Like-for-like growth.** vs the same period last year for the same store set (LFL / comp-store), so new openings don't flatter the trend.
5. **Rank and gap.** League-table stores by sales/sqm within cohort; for each, show the gap to cohort median and which driver (traffic / conversion / basket / mix) explains the gap.

## Interpretation rules (guardrails)
- **Normalise before ranking.** Absolute sales rank = size rank. Always rank on sales/sqm (or per-basket) within a like-for-like cohort; state the cohort and period.
- **Real numbers only.** Exclude returns/voids and closed/holiday trading days; align periods (equal number of trading days) before comparing, and weight multi-store rollups by store, not by simple average.
- **Decompose, don't just score.** A single index hides the cause. sales/sqm = traffic × conversion × basket size ÷ sqm — attribute the variance to a specific lever.
- **Minimum sample & maturity.** Need >=30 trading days and >=12 months open for a stable read; flag ramp-up stores separately.
- **Controllable vs structural.** Catchment, competition and store age are structural; conversion and basket compliance are controllable. Point the recommendation at the controllable lever.

## Output shape
- **League table:** store · banner · sqm · net sales (MMK) · sales/sqm · basket size · txns · LFL growth % · rank · gap-to-median.
- **KPIs:** cohort median sales/sqm, best/worst controllable gap, count of stores below median.
- **Driver callout:** per under-performer, the one lever explaining most of the gap.
- **So-what:** targeted store actions. Hand off to `dashboard-pro` for an interactive league table, or `excel-workbook` / `pdf-report` for the ops review.

## Worked example
> **City Express convenience cohort, 41 stores, last quarter.**
> Cohort median sales/sqm = MMK 1.42m. **Store 27 = MMK 0.98m/sqm (rank 38)**: traffic in line with median, but basket size MMK 6,800 vs cohort 8,300 (−18%) and units/basket 2.1 vs 2.9 — shoppers buy fewer items, not cheaper ones. Meanwhile **Store 4 = MMK 2.05m/sqm (rank 1)** on strong fresh/chilled attachment.
> **Decision:** Store 27's problem is basket build, not footfall — audit promo end-caps and grab-and-go adjacencies, replicate Store 4's chilled-drinks-at-till layout. No point chasing traffic there; the median-gap is a merchandising fix.

## Related
- `footfall-conversion` — turn the transaction/traffic proxy into a true conversion rate.
- `market-basket` — find the adjacencies that lift basket size at laggard stores.
- `promo-effectiveness` — check whether a store's dip is promo compliance, not structure.
