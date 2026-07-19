---
name: waste-management
when: on_intent
description: Tracks City Holdings' waste — total generated, diverted from landfill, and recycling rate by site and stream — the ESG/sustainability skill that turns waste-hauler and bin data into diversion KPIs against the group's zero-to-landfill target.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "waste / recycling rate / diversion / how much goes to
  landfill / are we hitting our waste target / waste by stream". Needs waste tonnage by stream
  (landfill, recycled, composted, hazardous) per site/period. Produces total generated, diversion
  %, recycling %, and a per-site/stream breakdown vs target.
---

# waste-management

City Holdings' malls, offices, and depots generate food, packaging, and general waste that its zero-to-landfill commitment and GRI 306 disclosure track. This skill converts hauler weigh-tickets and bin logs into diversion and recycling rates, so the sustainability team knows what share of waste is genuinely kept out of landfill — and which sites and streams are dragging the number.

## The method

1. **Classify streams.** Split every tonnage into landfill / recycled / composted / recovered / hazardous. State the streams covered.
2. **Total generated.** `total = Σ all streams` per site and period, kept in tonnes (or kg, stated).
3. **Diversion rate.** `diversion % = (total − landfilled) / total × 100` — the share kept out of landfill by any means (recycle + compost + recovery).
4. **Recycling rate.** `recycling % = recycled / total × 100` — the narrower, stricter measure. Report both; they are not the same.
5. **Per-stream and per-site breakdown.** Show the mix so a high diversion driven only by composting is visible.
6. **Vs target & trend.** Compare diversion to the group target, Δ vs prior period, and rank worst sites by landfilled tonnage.

## Interpretation rules (guardrails)

- **Real numbers only, in tonnes (or kg).** State the period, the streams, and which sites. No fabricated weigh-tickets.
- **Diversion ≠ recycling.** Don't headline a diversion rate as if it were recycling; a reader assumes recycling. Show both.
- **Cite the source and any estimates.** Volume-to-weight conversions and un-weighed skips are estimates — flag them; hauler weigh-tickets are the trusted source.
- **Hazardous waste is reported separately.** Never fold hazardous into the diversion rate to flatter it.
- **No weigh data, no green.** A site without weigh-tickets is partial coverage; don't infer its landfill as zero.

## Output shape

- **Headline:** total generated · diversion % · recycling % · vs target · period.
- **Stream table:** landfill · recycled · composted · recovered · hazardous · total, per site.
- **Site leaderboard:** worst-diverting sites by landfilled tonnage.
- Hand off to `esg-reporting` (GRI 306), `excel-workbook` for the waste register, `deck-pro` for the circularity slide.

## Worked example

> **Q2 2026, City Holdings malls (6 sites), target diversion ≥65%:**
> **Diversion 61% (watch) — but recycling only 34%; composting carries the number.**
> - Best mall 78% diversion; worst (Yangon-Central) 44%, no organics collection → all food to landfill.
> - Hazardous (fluorescent tubes, batteries) 2.1 t reported separately, 100% licensed disposal.
> - **Decision:** diversion misses target because two malls lack food-waste composting — roll out organics collection there before headlining the recycling rate, which is the weaker metric.

## Related

- `esg-reporting` (skill) — diversion/recycling feed the GRI 306 disclosure.
- `water-usage` (skill) — sibling resource-efficiency metric.
- `sustainability-scorecard` / `deck-pro` (skills) — the circularity board view.
