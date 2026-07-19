---
name: sales-productivity
when: on_intent
description: Measure sales-force productivity — revenue per rep, per visit and per active day, plus activity-to-outcome ratios — so City Holdings' distribution and trade-sales managers (Pahtama, Premium) see who converts effort into sales and where field time is wasted.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "how productive are our reps", "revenue per rep / per visit / per call",
  "who's efficient vs busy-but-unproductive", "activity vs results", "strike rate / lines per visit / calls
  per order", "field-time ROI". Needs: per-rep sales (MMK), visit/call/order counts, active days, outlets
  covered, and headcount. Produces: productivity KPIs per rep, activity-to-outcome ratios, the efficient vs
  low-yield reps, and the coaching/redeploy action.
---

# sales-productivity

Two reps can log the same number of visits and post very different sales. City Holdings' field force is a major cost, and management needs to know who turns activity into revenue and who is merely busy. This skill computes the productivity ratios — revenue per rep, per visit, per active day, and the activity-to-outcome strike rates — so managers reward the efficient, coach the low-yield, and stop measuring effort as if it were results.

## The method
1. **Output per unit of effort.** `revenue per rep`, `revenue per visit = sales ÷ productive visits`, `revenue per active day`; state the period and headcount basis (FTE, not names on a list).
2. **Activity-to-outcome ratios.** Strike rate = orders ÷ visits; lines per productive call; average order value (MMK); calls per order. These separate "many visits, few orders" from "few visits, high yield".
3. **Effort vs outcome scatter.** Plot activity (visits/calls) against output (MMK). Four quadrants: high-effort/high-output (stars), low-effort/high-output (efficient), high-effort/low-output (busy but unproductive — the coaching target), low/low.
4. **Normalize.** Adjust for territory potential and coverage load (from `territory-analysis`) — a low revenue-per-visit in a thin territory isn't the rep's fault.
5. **Diagnose & act.** Per low-yield rep, name whether it's targeting (wrong outlets), pitch (low strike rate) or mix (low order value), and the specific coaching or redeploy move.

## Interpretation rules (guardrails)
- Real numbers only, MMK; state the **period**, headcount basis, and what counts as a "productive" visit (drop the non-selling admin visits).
- **Exclude stale/duplicate deals** and ramp-up/new reps from peer ranking (footnote them) — a rep in month one isn't comparable to a tenured one.
- Effort is not achievement — never rank on activity alone; the point is output per unit of effort.
- Normalize for territory before judging a rep — a strong rep in a weak patch can look unproductive; pair with `territory-analysis`.
- Small samples swing strike rates — a rep with 8 visits at 50% is noise; cap or footnote low-base reps.
- Average order value can hide a channel mix difference (trade tenders vs distribution reorders) — segment before comparing.

## Output shape
- **Headline:** team revenue per rep/per visit + the most and least productive rep (normalized).
- **Table:** per rep — sales (MMK), visits, strike rate, revenue/visit, revenue/day, AOV; vs team median.
- **Chart:** effort-vs-output scatter (quadrants); revenue-per-visit bar (hand to `visualization-builder`).
- **So-what:** the busy-but-unproductive reps and the coaching lever each needs; territory context → `territory-analysis`, quota view → `quota-attainment`, best-practice to replicate → `distributor-scorecard`, tracker → `excel-workbook`.

## Worked example
> **User:** "Which reps are productive vs just busy in the Mandalay distribution team?"
>
> Team revenue/visit **MMK 71K**. Rep Aung logs the most visits (312) but revenue/visit **MMK 38K** and strike rate **22%** — busy-but-unproductive (calling the wrong outlets). Rep Thida: 190 visits, revenue/visit **MMK 118K**, strike rate 47% — efficient, and her territory potential is only median (not a soft patch).
>
> **So what:** Aung's problem is targeting not effort — ride-along + re-point him at higher-value outlets (borrow Thida's call list logic) rather than pushing more visits; replicate Thida's outlet-selection across the team. Send the targeting fix to `territory-analysis`.

## Related
- `territory-analysis` (skill) — normalizes productivity for territory potential and load.
- `quota-attainment` (skill) — the target-tracking view that sits above productivity.
- `route-to-market` (skill) — the route/visit economics behind revenue per visit.
