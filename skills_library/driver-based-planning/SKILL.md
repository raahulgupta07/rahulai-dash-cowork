---
name: driver-based-planning
when: on_intent
description: FP&A driver-based plan for City Holdings — build the plan bottom-up from operational drivers (footfall × conversion × basket, stores × avg-sales/store, headcount × cost/head) instead of last-year-plus-X%. Pick this when someone asks "build the plan from the drivers", "what assumptions drive revenue", or "model the plan bottom-up".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user wants a plan/budget built from operational drivers rather than a top-line growth %,
  or asks which assumptions move the number. Needs the driver actuals per company (footfall, conversion, basket
  size, store count, sales/store, headcount, cost/head — whatever the business runs on) plus target/assumed rates
  (MMK). Produces a driver tree, the resulting plan, and a driver sensitivity ranking.
---

# driver-based-planning

"Grow 8%" tells no one what to do; "add 4 stores, hold conversion at 32%, lift basket to 24,500 MMK" is a plan
people can execute and be held to. Driver-based planning decomposes each City Holdings company's revenue and cost
into the operational levers it actually pulls — so retail plans on footfall and basket, F&B on covers and average
cheque, distribution on outlets covered and drop size — and the plan changes only when a driver changes.

## The method
1. **Pick the driver tree per company.** Retail (City Mart/Ocean): `revenue = footfall × conversion% × basket`.
   Pharmacy (City Care): `scripts/day × days × value/script + OTC basket`. F&B (Seasons): `covers × avg cheque`.
   Distribution (Pahtama/Premium): `active outlets × drop size × drops/month`. Property: `NLA × occupancy% × rent/sqft`.
2. **Get the base rates from actuals.** Pull each driver's trailing actual (e.g. footfall 180k/mo, conversion 31%,
   basket 23,800 MMK) — never assume a rate you can query.
3. **Set the planned rate with an explicit assumption.** Each forward rate = base × assumption (conversion +1pt,
   basket +3% price/mix, +4 stores in H2). Record every assumption as a stated line, not a hidden multiplier.
4. **Build cost the same way.** People cost = headcount × cost/head; occupancy = stores × rent/store; COGS = revenue ×
   (1 − gross margin%). Don't plug a lump cost that isn't tied to a driver.
5. **Roll the tree to the plan.** Multiply drivers per period per company, sum to group. The plan IS the driver math.
6. **Rank driver sensitivity.** Flex each driver ±1 unit/point and record the MMK swing — this shows which lever matters
   (usually basket and store count dwarf small conversion moves).

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a driver rate. State period & currency (MMK) and list every assumption.
- **Every plan MMK must trace to a driver × rate** — if a line can't be decomposed, label it a manual plug, don't bury it.
- Keep price and volume separate in basket/cheque growth (a 3% price rise ≠ 3% more units) — mixing them hides the real lever.
- New-store/new-outlet steps are dated events with a ramp curve, not a smooth annual rate.
- Sensitivity is one-driver-at-a-time; don't flex correlated drivers together and call it one lever.

## Output shape
- A driver tree per company: driver | base rate | planned rate | assumption | resulting MMK.
- The bottom-up plan (revenue + cost + margin) per company and group roll-up.
- A tornado/sensitivity ranking: MMK swing per ±1 unit of each driver, biggest lever first.
- For a file, hand off to `excel-workbook` (driver model with an assumptions tab) or `pdf-report` for the plan narrative.

## Worked example
> **"Build the Seasons F&B plan from the drivers."** Base: 6 outlets × 4,200 covers/mo × 18,500 MMK cheque = 466m MMK/mo.
> Plan: +2 outlets in H2 (ramp 60%→100% over 3mo), hold covers, lift cheque +4% (2% price, 2% mix) → FY revenue
> **6.35bn MMK vs 5.71bn last year (+11.2%)**, of which +7.8pts is the two new outlets. Sensitivity: +500 covers/outlet =
> +330m MMK (the swing lever); +1% cheque = +64m. **Decision:** commit the plan on the outlet openings, but since covers
> dominate, gate H2 sign-off on the pre-opening footfall test — hand the ramp assumption to `rolling-forecast`.

## Related
- `rolling-forecast` — carry the driver plan forward and re-base it each period on actual driver run-rate.
- `what-if-scenario` — flex the driver assumptions into upside/base/downside cases.
- `headcount-planning` — the people-cost driver branch in detail.
