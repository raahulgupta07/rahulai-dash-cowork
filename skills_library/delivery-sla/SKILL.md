---
name: delivery-sla
when: on_intent
description: Delivery and service-level performance analysis for City Holdings Transport & Logistics — on-time %, SLA breaches, late-delivery causes, by route and region. Shows where the promise to the customer is being kept or broken.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about on-time delivery, SLA breaches, late deliveries, failed/returned
  deliveries, or performance by route/region/customer. Data needed: a delivery log (order, promised
  date/window, actual delivery datetime, route, region, status, failure reason). Output: on-time %,
  breach counts and causes, ranked by route/region with the worst lanes named.
---

# delivery-sla

Every late or failed drop in City Holdings' Transport & Logistics network is a broken promise and a
cost — a redelivery, a penalty, or a lost customer. This skill reads the delivery log against the
committed windows to show exactly where service is failing, why, and on which lanes — so the ops team
fixes the two routes causing most of the misses instead of chasing the average.

## The method

1. **On-time %.** `on_time_% = on_time_deliveries / total_deliveries × 100`, where on-time =
   `actual_delivery ≤ promised_window_end`. Define "delivered" explicitly (first-attempt success vs
   eventual success — they answer different questions; report first-attempt as the headline).
2. **Breach rate + severity.** `breach_% = 100 − on_time_%`; bucket lateness (≤2h / same-day /
   next-day / 2+ days). A 5-minute miss and a 2-day miss are not the same failure — weight by hours late.
3. **Failure causes.** Group breaches by `failure_reason` (traffic, customer-unavailable, address,
   stock-out, vehicle breakdown). This is the actionable part — the Pareto of why.
4. **By route + region.** On-time % per route and per region; rank ascending. Compute the breach
   contribution (`route_breaches / total_breaches`) so a big low-performing lane outranks a tiny
   perfect one's inverse.
5. **Rank + attribute.** Name the worst lanes by breach contribution and their dominant cause; that
   pair — lane × reason — is the fix list.

## Interpretation rules (guardrails)

- **Real numbers only.** Never impute a delivery time to complete a record; a missing actual datetime
  is "unknown", excluded from the on-time denominator with the exclusion stated.
- **Define the window precisely.** On-time depends entirely on promised-window logic (end vs start,
  business hours) — state the rule so 92% is reproducible.
- **State the period + volume.** A route at 100% on 4 deliveries isn't your best lane — apply a
  minimum volume (n ≥ 30) before ranking, label thin lanes.
- **First-attempt vs eventual.** Keep them separate; blending flatters the number.
- **A NULL route/reason never wins.** Unattributed breaches are a data gap — exclude from "top cause",
  flag for capture.

## Output shape

- **KPIs:** on-time % (first-attempt), breach count, redelivery/penalty cost (MMK) if available.
- **Tables:** on-time % by region · worst routes by breach contribution · breach causes (Pareto).
- **So-what:** the lane × cause pair to fix first, and the breaches it would remove.
- Hand off to `dashboard-pro` for the region heatmap, `pdf-report` for an ops review.

## Worked example

> **Transport & Logistics — delivery SLA, week 26.**
> On-time **88.4%** first-attempt across 9,120 drops → **1,058 breaches**. Region view: Mandalay 82%
> vs Yangon 91%. Two routes carry 41% of all breaches; the dominant cause on both is
> **customer-unavailable (36%)**, not traffic. **Decision:** add a pre-arrival SMS window on those two
> Mandalay routes (attacks the unavailable cause) — closing half of it lifts group on-time from 88.4%
> to ~90.3% and removes ~190 redeliveries/week.

## Related

- `fleet-utilization` (skill) — the vehicles and routes running these drops.
- `dashboard-pro` (skill) — renders the region/route on-time heatmap.
- `pdf-report` (skill) — formats the weekly ops SLA review.
