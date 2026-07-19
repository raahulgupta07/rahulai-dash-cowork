---
name: daypart-sales
when: on_intent
description: Sales by daypart / hour for Seasons cafés and bakery — peak hours, staffing vs demand, and product mix by time of day, so managers roster to the rush and bake to the curve instead of a flat daily total.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about sales by hour or daypart, peak/quiet hours, when the rush is,
  staffing vs demand, labour cost vs sales by hour, or how product mix changes through the day.
  Needs timestamped transaction lines (store, datetime, item, qty, revenue); optionally rostered
  staff-hours by store×hour for the staffing overlay. Produces an hourly/daypart sales profile,
  a staffing-vs-demand gap, product-mix-by-time, and a roster / bake-timing action.
---

# daypart-sales

A café's day is not flat: Seasons lives on a morning coffee-and-pastry rush, a lunch peak, and long
quiet stretches between. A single daily sales total hides all of it — and hides the two decisions that
matter most: when to put staff on the floor, and when to bake. This skill profiles sales by hour and
daypart per store, overlays the staff roster to expose over- and under-staffed hours, and reads how the
product mix shifts through the day (pastries AM, savoury/lunch midday, cakes/coffee PM) so both the
roster and the bake schedule follow real demand.

## The method

1. **Bucket by daypart and hour** — assign each transaction to an hour and a daypart
   (`Early / Morning-rush / Midday / Afternoon / Evening`, store-configurable). Aggregate qty, MMK
   revenue and transaction count per store × daypart × hour.
2. **Build the demand curve** — average by hour across comparable days (weekday vs weekend separately —
   never blend them), so a "typical Tuesday" curve isn't flattened by Sunday. Identify peak and trough hours.
3. **Staffing vs demand** — overlay rostered `staff_hours` per store×hour. Metrics: `sales_per_labour_hour
   = revenue / staff_hours` and a demand-share vs labour-share gap. Hours where labour share >> demand
   share = over-staffed; demand share >> labour share = under-staffed (slow service, lost sales at peak).
4. **Product mix by time** — for each daypart, the category/item share of sales. This drives bake TIMING
   (when each product needs to be ready) not just bake QUANTITY.
5. **Store shape comparison** — cluster stores by curve shape (commuter-morning vs mall-evening) so
   staffing and bake templates fit the site, not a chain-wide average.

## Interpretation rules (guardrails)

- **Real numbers only; state the period and day-type.** Always separate weekday/weekend and note the
  date range — a curve built on a holiday week misleads the roster.
- **Enough days to be a pattern.** Don't call an "hourly peak" off one or two days; require a stable
  sample and mark thin-history stores/hours as INDETERMINATE.
- **Staffing overlay needs a real roster.** If staff-hours aren't available, report the demand curve and
  mix but mark the staffing gap as UNAVAILABLE — never infer headcount from sales.
- **Correlation, not proof, on lost sales.** An under-staffed peak with a service queue SUGGESTS lost
  sales; state it as a hypothesis to test, not a booked number, unless stockout/wait data backs it.
- **Timezone and clock drift.** Confirm transaction timestamps are in local store time before bucketing —
  a UTC/local mix-up shifts the whole curve.

## Output shape

- **KPIs:** peak hour and peak daypart (MMK) · sales-per-labour-hour at peak vs trough · #store-hours
  flagged over/under-staffed.
- **Tables:** hourly sales profile (qty, MMK, txns) per store; staffing-vs-demand gap by hour; product
  mix by daypart.
- **Charts:** hourly demand curve with staff-hours overlay (line + bars); product-mix-by-daypart (stacked bar).
- Hand off to `excel-workbook` (roster / bake-timing model) or `dashboard-pro` (live daypart board), or
  `pdf-report` for a store-ops staffing readout.

## Worked example

> **Seasons — flagship café, weekday profile, 2026-06-16 to 07-11:**
> Two clear peaks: **07:30–09:00** (coffee + pastry, 28% of daily MMK in 90 minutes) and **12:00–13:30**
> lunch (24%). 15:00–17:00 is a trough (7%). Staffing overlay: the store rosters 4 staff flat 08:00–18:00
> → the 07:30 rush is UNDER-staffed (demand share 18% vs labour share 10%, queue observed) while 15:00–17:00
> is OVER-staffed (labour 20% vs demand 7%). Product mix: pastries 61% of AM-rush units but only 22% at
> lunch, where savoury/sandwiches lead — yet the savoury bake currently lands at 11:00, cutting it fine.
> **Action:** shift one opener earlier to cover the 07:30 peak and pull one afternoon shift, lifting
> sales-per-labour-hour at peak; move the savoury bake to be shelf-ready by 11:15 for the lunch curve.

## Related

- `wastage-analysis` (skill) — the demand-by-hour curve is what you size the bake plan against to cut afternoon waste.
- `recipe-costing` (skill) — weight which item margins matter by when and how much they sell.
- `rx-otc-mix` (skill) — the by-time-of-day analogue for City Care's category counters.
