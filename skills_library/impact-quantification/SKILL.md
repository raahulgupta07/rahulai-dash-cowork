---
name: impact-quantification
description: Estimate and frame the business impact of a finding in money, time, or risk — size the prize. Turns "Digital converts better" into "≈ $1.2M/yr if we rebalance." Uses observed rates and states the assumptions + range. The skill that makes findings actionable by making them worth acting on.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger: "what's this worth / size the impact / how much / is it worth it / quantify the
  opportunity". Apply after a finding or recommendation so its value is explicit, not left
  for the reader to guess.
---

# impact-quantification

A finding without a size gets ignored; a finding worth $1.2M gets a meeting. This skill
puts a defensible number on the opportunity or risk — grounded in observed rates, bounded
by a range, honest about assumptions — so decisions are made on stakes, not vibes.

## The method

1. **Define the impact unit.** Money, time saved, risk reduced, users retained — whatever
   the decision-maker optimizes.
2. **Build the estimate from observed rates.** Volume × the rate the data actually shows,
   not an invented lift. "1,000 calls × 13pp higher conversion = 130 more successes × $X."
3. **Bound it.** Low / base / high on the key uncertain input — a point estimate is
   overconfident.
4. **State assumptions + horizon.** What's held constant, over what period (per month/year),
   what would change it.
5. **Compare to effort.** Frame against the cost/effort to capture it (rough ROI), so
   "worth it?" is answerable.

## Interpretation rules (guardrails)

- **Observed rates, not wishful lifts.** Use the conversion/retention the history shows;
  never assume an improvement the data doesn't support.
- **Always a range.** Low/base/high; label it an estimate, not a measured result.
- **State the horizon.** "$100K/month" vs "$100K one-off" are different decisions.
- **Net, not gross, where possible.** Subtract the cost to capture; a gross number oversells.
- **Don't manufacture precision.** "$1.0-1.4M" is more honest than "$1,237,500."

## Output shape

- **Headline:** the base-case impact + unit + horizon.
- **Range:** low / base / high on the key assumption.
- **Assumptions:** rates used, what's held, the horizon.
- **Worth it?:** rough impact vs effort.

## Worked example

> **Finding:** Digital converts 13pp higher; 1,000 Phone calls/mo could shift.
>
> **Impact: ≈ $1.2M/yr (base case).**
> 1,000 calls × 13pp × $X/success × 12 mo. Range: **$0.9M – $1.4M** (Digital rate 64-72%).
> Assumes capacity exists, other channels flat. Effort = a routing change → **high ROI.**

## Related

- `what-if-scenario` (skill) — the projection this sizes.
- `recommend-actions` (skill) — impact × effort drives the prioritization.
- `executive-summary-generator` (skill) — leads with this number.
