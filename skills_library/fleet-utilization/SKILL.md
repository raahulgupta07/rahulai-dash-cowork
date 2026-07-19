---
name: fleet-utilization
when: on_intent
description: Fleet and vehicle utilization analysis for City Holdings Transport & Logistics — trips per vehicle, km, idle time, cost per drop, and under-used assets. Finds the trucks and vans that aren't earning their keep.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about fleet utilization, trips per vehicle, kilometres, idle/standing
  time, cost per drop/delivery, or which vehicles are under-used. Data needed: a trip/route log
  (vehicle, date, trips, drops, distance_km, active_hours) + vehicle cost lines (fuel, driver,
  lease/depreciation). Output: per-vehicle utilization, cost per drop, and the idle assets to redeploy.
---

# fleet-utilization

City Holdings' Transport & Logistics arm earns per drop but pays per vehicle whether it moves or not.
This skill reads the trip log and the cost lines together to expose the spread between the fleet's
best and worst assets — trips run, distance covered, hours idle, and the all-in cost of each delivery
— so under-used trucks get redeployed or off-hired instead of sitting on the balance sheet.

## The method

1. **Utilization per vehicle.** `trips_per_vehicle` and `active_days / calendar_days × 100`
   (availability-adjusted — exclude workshop days from the denominator, state that). Add
   `capacity_utilization = drops_carried / capacity` where load data exists.
2. **Distance + productivity.** Total and mean `distance_km`; `drops_per_100km` and
   `drops_per_active_hour` separate a busy vehicle from a merely far-driven one.
3. **Idle / standing time.** `idle_% = (available_hours − active_hours) / available_hours × 100`.
   Standing time is paid capacity earning nothing — the core of "under-used".
4. **Cost per drop.** `cost_per_drop = (fuel + driver + lease/deprec + maintenance) / total_drops`
   (MMK). Compute per vehicle and per route type; a high cost-per-drop is either low volume or long
   empty running — the two ratios above tell you which.
5. **Rank + flag.** Sort by utilization and cost-per-drop; flag vehicles in the bottom quartile on
   trips AND the top quartile on cost-per-drop as redeploy/off-hire candidates, named.

## Interpretation rules (guardrails)

- **Real numbers only.** Never fabricate km or drops to fill a vehicle's row; a vehicle with no log
  is "no data", not zero-utilised — separate genuine idle from missing telematics.
- **Adjust the denominator for downtime.** A truck in the workshop 20 days isn't "under-used" — use
  available days, and state the adjustment.
- **State the period.** Utilization over a week vs a quarter reads completely differently; print it.
- **Don't rank on cost-per-drop with tiny drop counts.** A vehicle with 3 drops has an unstable
  ratio — apply a minimum (e.g. n ≥ 30 drops) before ranking or label "low sample".
- **A NULL vehicle never wins.** Unattributed trips/costs are a data gap, excluded from rankings.

## Output shape

- **KPIs:** fleet utilization %, mean trips/vehicle, mean idle %, blended cost per drop (MMK).
- **Per-vehicle table:** vehicle · active days · trips · km · idle % · cost/drop · flag.
- **So-what:** the 2–3 redeploy/off-hire candidates and the MMK/month they cost while idle.
- Hand off to `dashboard-pro` for the fleet grid, `excel-workbook` for the vehicle-level detail.

## Worked example

> **Transport & Logistics — Yangon depot, June.**
> Fleet utilization **71%** (available-day basis); mean 42 trips/vehicle. Truck YGN-7134: 61 active
> days but only 96 drops, idle 34%, **cost/drop MMK 18,900** vs depot median MMK 11,400 — bottom
> quartile on trips, top quartile on cost. Two vans similar. **Decision:** redeploy YGN-7134 to the
> under-served east route (currently sub-contracted at MMK 22,000/drop); reallocating ~120 drops/month
> saves ~MMK 0.4m/month and lifts its utilization above 85%.

## Related

- `delivery-sla` (skill) — whether those trips also arrived on time.
- `payroll-analysis` (skill) — the driver cost inside cost-per-drop.
- `dashboard-pro` (skill) — renders the per-vehicle utilization grid.
