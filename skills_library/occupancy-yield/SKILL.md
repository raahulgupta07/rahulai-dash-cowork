---
name: occupancy-yield
when: on_intent
description: Property occupancy and yield analysis for City Properties / City Ventures — occupied vs vacant sqft, rental yield %, and revenue per sqm by asset. Turns a City Holdings mall/retail portfolio into a per-asset performance read.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about occupancy, vacancy, rental yield, revenue per sqm/sqft,
  or "how is this mall/asset performing". Data needed: a lettable-area register (asset, unit,
  lettable_sqft, occupied flag/tenant) + contracted rent + asset value/cost. Output: per-asset
  occupancy %, yield %, revenue density, ranked with the drag assets named.
---

# occupancy-yield

City Holdings runs malls and retail leasing through City Properties / City Ventures; every empty
unit is rent the group never bills and yield it never earns. This skill converts the space register
and rent lines into the three numbers a portfolio manager actually acts on — how full each asset is,
what it yields on its value, and how hard each occupied sqm works — so capital and leasing effort go
to the assets that are dragging.

## The method

1. **Occupancy by area, not by unit.** `occupancy_% = occupied_sqft / total_lettable_sqft × 100`.
   Weight by area — ten small let kiosks do not offset one dark anchor unit. Report both physical
   occupancy (leased) and, if a signed-not-open flag exists, committed occupancy separately.
2. **Vacant exposure.** `vacant_sqft = total_lettable − occupied`; value it at the asset's average
   achieved rent/sqm/yr → annualised revenue at risk (MMK). This is the "so what" of a low %.
3. **Rental yield.** `yield_% = annual_contracted_rent / asset_value × 100` (use cost or latest
   valuation — state which). If only monthly rent exists, annualise (`×12`) before dividing.
4. **Revenue density.** `revenue_per_sqm = annual_rental_income / total_lettable_sqm` (and a
   `per_occupied_sqm` variant to separate a leasing problem from a pricing problem).
5. **Rank + attribute.** Sort assets by yield and by occupancy; flag any asset below the portfolio
   median on both. Name the single largest vacant block driving each laggard.

## Interpretation rules (guardrails)

- **Real numbers only.** Never invent a valuation or a rent to complete a ratio — if asset_value is
  NULL, report occupancy and revenue density and mark yield "n/a (no valuation)".
- **Annualise consistently.** Mixed monthly/annual rent silently 12×-distorts yield. Convert to
  annual once, state the basis.
- **Denominator is lettable area.** Exclude common area / back-of-house from total_lettable, or
  occupancy is understated. State what's in the denominator.
- **State the as-of date and period.** Occupancy is a snapshot; income is a period — don't blend a
  today snapshot with last-year's rent without saying so.
- **A vacant unit never "wins".** In any ranking, exclude/label NULL-tenant rows; they are the
  problem, not a top performer.

## Output shape

- **Portfolio KPIs:** overall occupancy %, weighted yield %, total vacant sqft + MMK at risk.
- **Per-asset table:** asset · lettable sqft · occupancy % · yield % · MMK/sqm · biggest vacant unit.
- **So-what:** the 1–2 assets below median on both, and the vacant block to backfill first.
- Hand off to `dashboard-pro` for the asset grid, or `excel-workbook` for the full register.

## Worked example

> **City Ventures — Q2 portfolio read.**
> City Mall Yankin: 18,400 / 21,000 sqft let → **87.6% occupancy**; contracted rent MMK 3.02bn/yr
> on a MMK 41bn valuation → **7.4% yield**, MMK 143,800/sqm. Junction East: 76% occupied, one dark
> 2,600 sqft anchor = **MMK 470m/yr at risk**, yield 5.1% — below portfolio median on both.
> **Decision:** prioritise the Junction East anchor backfill; a single lease closes ~2.4 pts of
> portfolio occupancy and ~MMK 0.47bn income before touching pricing.

## Related

- `rent-roll` (skill) — the tenant-level rent lines this aggregates.
- `lease-expiry` (skill) — today's occupancy vs the void risk coming from expiries.
- `dashboard-pro` (skill) — renders the per-asset occupancy/yield grid.
