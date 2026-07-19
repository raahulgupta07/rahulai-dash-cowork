---
name: capacity-planning
when: on_intent
description: IT capacity planning for City Holdings corporate IT — utilization vs headroom and forecast run-out for compute, storage, network, and database across stores POS, ERP, and cloud. Shows what's about to run out and when to add capacity.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about capacity, utilization vs headroom, saturation, growth/forecast, or when a
  resource will run out (CPU, memory, storage, network bandwidth, DB connections, license seats). Data needed: a
  utilization time series (resource, capacity limit, used amount over time, site/system). Output: current
  utilization %, remaining headroom, and a forecast run-out date ranked by urgency.
---

# capacity-planning

City Holdings' IT resources have hard ceilings — a store's WAN link, an ERP database's storage, a cloud compute
quota. Hit the ceiling during trading and systems slow or stop; over-provision everywhere and capital is wasted.
This skill reads utilization trends to show what's near saturation, how much headroom is left, and WHEN each
resource runs out at the current growth rate — so capacity is added just ahead of need, on the resources that
actually need it, not everywhere.

## The method

1. **Current utilization.** `utilization_% = used / capacity × 100` per resource, using the RIGHT statistic —
   peak (95th percentile) for latency-sensitive resources (POS network, CPU), average for storage. State which.
2. **Headroom.** `headroom = capacity − used` (absolute) and `headroom_% = 100 − utilization_%`. Absolute matters:
   10% headroom on a huge array ≠ 10% on a tiny one.
3. **Growth rate.** Fit a trend on the utilization series (linear or recent-slope) to get consumption per period.
   Use recent history, not the full life — growth accelerates.
4. **Forecast run-out.** `time_to_full = headroom / growth_rate` → a projected saturation date per resource. Flag
   anything crossing a threshold (e.g. 85%) inside the procurement lead time — that's the act-now list.
5. **Rank + attribute.** Order resources by run-out date, weighted by business impact (a store-POS DB outranks a
   dev server). Name the soonest, highest-impact resources.

## Interpretation rules (guardrails)

- **Real numbers only.** Forecast only where a genuine trend exists; a flat or noisy series gives no reliable
  run-out — report "insufficient trend", don't fabricate a date.
- **Peak vs average, stated.** A resource can average 50% and peak 98% at trading close — use peak for
  saturation-sensitive resources and say which statistic drove the number.
- **State the period + lead time.** A run-out date is only actionable against procurement lead time — compare the
  two explicitly.
- **Headroom in real units + MMK.** Express headroom in GB/Mbps/vCPU and, where known, the MMK to add the next
  increment — that's the decision.
- **Findings, not blame.** Attribute to resources and systems. A NULL resource/series never ranks — flag the
  monitoring gap.

## Output shape

- **KPIs:** resources over threshold, soonest run-out date, count running out inside lead time.
- **Tables:** utilization % (peak/avg) by resource · headroom in real units · forecast run-out ranked by date.
- **So-what:** the resource to expand first, its run-out date, and the MMK/lead time to add capacity.
- Hand off to `dashboard-pro` for the utilization + forecast view, `pdf-report` for a capacity review.

## Worked example

> **Corporate IT — capacity forecast, Q3.**
> The central ERP database is at **88% storage** (average) growing ~2%/week → forecast full in **~6 weeks**,
> inside the 8-week procurement lead time for the next array — the act-now item. The busiest store region's WAN
> peaks at **94%** at 6pm close (average only 61%, which hid it). Cloud compute has ample headroom. **Decision:**
> raise the ERP storage purchase now (run-out precedes lead time) and upgrade the peaking WAN link — sized in GB
> and Mbps, this avoids a month-end ERP stall and trading-hour POS slowdowns.

## Related

- `system-uptime` (skill) — the outages saturation would cause.
- `cloud-cost` (skill) — the spend impact of adding cloud capacity.
- `asset-inventory` (skill) — the hardware estate being scaled.
