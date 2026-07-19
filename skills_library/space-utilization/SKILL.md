---
name: space-utilization
when: on_intent
description: Measures how well City Holdings actually uses its space — occupancy, desk/seat usage, and cost per occupied seat — so the admin team can right-size offices and retail floors instead of paying for empty area. The facilities space-efficiency lens, in MMK.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "how full is the office / desk occupancy / are we paying for empty
  space / cost per seat / do we need this floor / hot-desk ratio / space efficiency". Needs
  capacity (desks/seats/sqft), actual occupancy (headcount or badge/booking data), and space cost.
  Produces an occupancy + cost-per-seat view with under/over-used space surfaced.
---

# space-utilization

City Holdings pays rent and facilities on every square foot whether a desk is used or empty — and after
hybrid working, a floor booked for 200 can run at 90 on a typical day. This skill measures real usage
against capacity: occupancy rate, seats actually used, and the cost of the empty share, so the admin
team consolidates floors or converts space on evidence rather than keeping everything "just in case".

## The method

1. **Define capacity** — per site/floor: desks or seats, and usable sqft. State whether capacity is physical desks or a target headcount.
2. **Measure occupancy** — occupancy = actual occupied / capacity, using the best signal available (badge swipes, desk bookings, or headcount vs seats). Average and peak both matter.
3. **Desk/seat usage** — for hot-desking, utilization = seats used at peak / seats provided; a low peak means over-provisioned space.
4. **Cost per seat** — cost per provided seat = space cost / capacity; cost per occupied seat = space cost / average occupied (the true unit cost you're paying).
5. **Empty-space cost** — (1 − occupancy) × space cost = MMK spent on unused capacity in the period.
6. **Rank** — lowest-occupancy floors and highest cost-per-occupied-seat first — the consolidation candidates.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent occupancy — a floor with no badge/booking feed is UNMEASURED, not "assumed full".
- **State the period and the signal.** Badge data, bookings, and headcount measure different things; name which and the days covered (exclude holidays).
- **Peak vs average are different decisions.** You can't consolidate below peak demand — report both; average justifies conversion, peak sets the floor.
- **Occupied-seat cost is the honest unit.** Cost per provided seat flatters you; the empty share is real MMK — lead with it.
- **Note estimates.** A short sampling window or a partial-team-return skews it — label it as indicative.

## Output shape

- **Space line:** overall occupancy % · peak % · cost per occupied seat (MMK) · empty-space cost (MMK).
- **Table:** site/floor · capacity · avg occupied · peak · occupancy % · cost/occupied-seat.
- **So-what:** the floor to consolidate/convert and the MMK it frees. Hand off to `dashboard-pro` for the occupancy heatmap, `excel-workbook` for the consolidation model.

## Worked example

> **City Holdings HQ, "Tower B floors 4–7", Q2 2026 (badge data, working days):**
>
> Capacity 320 desks. Average occupied **142 (44%)**, peak 205 (64%).
> - Cost per provided seat 480k MMK/qtr; cost per occupied seat **~1.08M MMK** — you're paying 2.3× the nameplate rate.
> - Empty-space cost = 56% × 154M MMK floor cost = **~86M MMK** idle this quarter.
> - **So what:** peak of 205 fits on three floors — consolidate floors 4–6 and sublet/convert floor 7; average is well below any consolidated capacity, and the freed floor recovers ~86M MMK/qtr.

## Related

- `facilities-management` (skill) — the per-sqft cost these seats are built on.
- `energy-consumption` (skill) — empty floors still draw HVAC/lighting.
- `travel-expense` (skill) — hybrid patterns behind low office occupancy.
