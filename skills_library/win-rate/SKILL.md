---
name: win-rate
when: on_intent
description: Compute sales/CRM win rate — won ÷ (won + lost) — sliced by segment, channel, product, rep and deal size, with loss-reason mix, so City Holdings' trade-sales and distribution teams (Pahtama, Premium) see where they convert and where they don't.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "what's our win rate", "win/loss by segment / product / rep / channel",
  "why are we losing deals", "close rate", "which deals do we win", "conversion of proposals to orders".
  Needs: closed opportunities with outcome (won/lost), value (MMK), segment/channel/product, rep/territory,
  close date, and loss reason where captured. Produces: overall + sliced win rate (count and value-weighted),
  loss-reason breakdown, and the segment/rep to fix or replicate.
---

# win-rate

Win rate is the cleanest read on whether the sales motion actually converts. For City Holdings' B2B trade-sales and key-account deals, a headline win rate hides the story — the team may crush small distribution reorders but lose every large modern-trade tender. This skill computes win rate the right way and slices it by segment, product, rep, channel and deal size, then reads the loss reasons so management knows exactly where to coach, re-price or walk away.

## The method
1. **Define the denominator.** `win rate = won ÷ (won + lost)` over CLOSED deals in the period. Decide up front whether open deals and "no-decision" are excluded (they usually are) and state it.
2. **Count and value.** Report BOTH count win rate and value-weighted win rate (won MMK ÷ closed MMK) — winning many small deals but losing the big ones shows only in the value view.
3. **Slice.** Break by segment, channel (distribution vs trade-sales vs retail), product/brand, rep/territory and deal-size band; keep slices to a minimum sample (n≥30 closed) or footnote the small base.
4. **Loss-reason mix.** Among lost deals, tally reason (price, stock/lead-time, competitor, no-budget, timing); this is the "why", not just the "how much".
5. **Diagnose & act.** Name the lowest-converting meaningful slice and the dominant loss reason, then the specific lever (pricing, coverage, product availability, rep coaching).

## Interpretation rules (guardrails)
- Real numbers only, MMK for value; state the **period** and that it's like-for-like (same window, same segment definition).
- **Exclude open and stale/duplicate deals** from win rate — only decided outcomes count; never impute an outcome or fabricate a loss reason.
- Small denominators swing wildly — a rep with 4 closed deals at 75% is noise; cap or footnote low-base slices.
- Count vs value can disagree — always show both and lead with whichever answers the question asked.
- A rising win rate with falling volume can mean over-qualifying (walking from winnable deals) — pair with `sales-pipeline`.
- Loss reasons are only as good as capture — note the % of lost deals with no reason logged rather than dropping them silently.

## Output shape
- **Headline:** overall win rate (count and value-weighted) + the worst meaningful slice.
- **Table:** win rate by segment/product/rep — count, value (MMK), win % each; Δ vs last period.
- **Chart:** win-rate bar by slice; loss-reason mix (hand to `visualization-builder`).
- **So-what:** the slice to fix and the loss reason to attack; feeds stage conversion to `sales-pipeline` and weighting to `sales-forecast`; coaching list → `sales-productivity`; brief → `pdf-report`.

## Worked example
> **User:** "What's our win rate by channel this half and why are we losing?"
>
> Overall win rate **34%** by count but **22%** by value. Distribution reorders convert 61%; modern-trade tenders only **18%** by value on 44 closed deals. Top loss reason on lost tenders = **price (47%)**, then lead-time (23%).
>
> **So what:** the value leak is entirely in large modern-trade tenders lost on price and lead-time — take a sharper tender-pricing band + a stocked-lead-time commitment to the top 5 chains before the next bid cycle; distribution is healthy, leave it. Feed the 18% tender conversion into `sales-forecast` weighting.

## Related
- `sales-pipeline` (skill) — uses these rates as stage conversion in the funnel.
- `sales-forecast` (skill) — win rate weights the forecast and the velocity formula.
- `deal-velocity` (skill) — combines win rate with cycle time and deal value.
