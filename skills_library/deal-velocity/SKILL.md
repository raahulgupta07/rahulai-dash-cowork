---
name: deal-velocity
when: on_intent
description: Measure sales/CRM deal velocity — cycle time by stage and the pipeline-velocity formula (deals × avg value × win rate ÷ cycle length) — so City Holdings' trade-sales and distribution teams (Pahtama, Premium) see how fast money moves through the pipeline and which lever speeds it up.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "how long do deals take", "sales cycle time / by stage", "deal / pipeline
  velocity", "how do we close faster", "where do deals stall", "revenue per day of pipeline". Needs: deals
  with stage-entry/exit timestamps, value (MMK), outcome (won/lost), segment/product/rep. Produces: average
  cycle time overall and per stage, a velocity figure (MMK/day), the bottleneck stage, and the lever to
  accelerate.
---

# deal-velocity

Two teams with the same win rate and pipeline can produce very different revenue if one closes in 30 days and the other in 90 — speed is money. This skill measures how long City Holdings' deals take, where they stall, and combines the four drivers into one **pipeline-velocity** number (MMK of revenue produced per day). It shows leaders which lever — more deals, bigger deals, higher win rate, or shorter cycle — moves the needle most, and which stage is the brake.

## The method
1. **Cycle time.** Per deal, days from entry to close (won); average overall and per stage (stage dwell = exit − entry). Use median alongside mean — a few marathon deals skew the mean.
2. **Bottleneck stage.** The stage with the longest dwell (and the one where deals sit vs advance) is the brake; separate slow-because-hard from slow-because-neglected.
3. **Pipeline velocity.** `velocity = (number of open qualified deals × average deal value × win rate) ÷ average cycle length (days)` → MMK produced per day. Pulls win rate from `win-rate`, value/count from `sales-pipeline`.
4. **Lever sensitivity.** Flex each of the four inputs ±10% and show which most changes velocity — usually cycle length and win rate, not raw deal count.
5. **Diagnose & act.** Name the bottleneck stage and the highest-leverage input, then the specific move (parallelize approvals, pre-qualify harder, standard proposal template, stocked lead-time).

## Interpretation rules (guardrails)
- Real numbers only, MMK and days; state the **period** and that cycle is measured on WON deals (or state if lost included); don't fabricate a timestamp.
- **Exclude stale/duplicate deals and outliers** — a deal parked open for a year distorts cycle time; report median with the mean and cap/footnote outliers.
- Velocity is a comparative tool, not an accounting figure — use it to compare segments/periods and test levers, not to book revenue.
- Segment before comparing — trade-sales tenders and distribution reorders have structurally different cycles; one blended average misleads.
- Faster is not always better — shrinking cycle by disqualifying winnable deals hurts; watch win rate and value alongside.
- A stage that's long because it's genuinely hard (regulatory tender approval) is a different fix from one that's long from neglect.

## Output shape
- **Headline:** average/median cycle time, pipeline velocity (MMK/day), and the bottleneck stage.
- **Table:** per-stage dwell time (days); velocity broken by segment; the four inputs and their sensitivity.
- **Chart:** stage dwell-time bars; velocity-lever tornado (hand to `visualization-builder`).
- **So-what:** the bottleneck to unstick and the highest-leverage input to push; funnel context → `sales-pipeline`, win-rate lever → `win-rate`, forecast impact → `sales-forecast`, tracker → `excel-workbook`.

## Worked example
> **User:** "How fast is our trade-sales pipeline and where do deals stall?"
>
> Median cycle **52 days** (mean 68 — a few tender marathons). Bottleneck = **Proposal → Negotiation, 24 days** (deals sit awaiting internal price approval). Velocity ≈ **MMK 4.9M/day** (34 qualified deals × MMK 21M × 34% win ÷ 52). Sensitivity: cutting cycle to 40 days lifts velocity ~30%, more than a 10% deal-count push.
>
> **So what:** the brake is internal price approval, not selling — parallelize the approval and pre-set tender price bands to shave the 24-day Proposal dwell; that single fix beats hunting more leads. Feed the shorter cycle into `sales-forecast`.

## Related
- `sales-pipeline` (skill) — supplies the deal count and value inputs to the velocity formula.
- `win-rate` (skill) — supplies the win-rate term in the velocity formula.
- `sales-forecast` (skill) — a faster cycle pulls forecast bookings forward.
