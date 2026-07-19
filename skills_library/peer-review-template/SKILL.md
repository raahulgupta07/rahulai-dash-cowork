---
name: peer-review-template
description: A structured second-look at an analysis — someone (or the agent, adversarially) checks the logic, the assumptions, the alternative explanations, and whether the conclusion follows from the evidence. Catches what the author is too close to see. The "have someone else check it" skill, run as a skeptic.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger for a high-stakes conclusion before it ships, or on request: "poke holes in this /
  review this / what am I missing / play devil's advocate". Run adversarially — the goal is
  to find the flaw, not to approve.
---

# peer-review-template

The author of an analysis is the worst person to catch its flaws. This skill runs the
skeptical second look — deliberately trying to break the conclusion — so weak logic and
alternative explanations surface before the audience finds them.

## The method — review as a skeptic

1. **Does the conclusion follow?** Is the claim actually supported by the evidence, or does
   it overreach? Correlation stated as cause?
2. **What's the alternative explanation?** For every "X caused Y", propose a rival cause
   (seasonality, a confounder, a data artifact) and check it was ruled out.
3. **Challenge the assumptions.** Take the load-bearing assumption and ask: if it's wrong,
   does the conclusion collapse?
4. **Check the numbers.** Sample size, grain, definition, reconciliation — the mechanical
   errors (`analysis-qa-checklist`).
5. **Verdict.** Holds / holds-with-caveats / doesn't-hold + the strongest objection.

## Interpretation rules (guardrails)

- **Try to refute, not to approve.** Default posture is skeptical; a review that finds
  nothing wrong should have actively looked.
- **Every causal claim gets a rival.** Name the alternative explanation and whether it was
  excluded — the single most valuable check.
- **Attack the load-bearing assumption.** If flipping it breaks the conclusion, that's the
  headline risk.
- **Specific objections.** "The Q2 spike could be the billing incident, not churn" beats
  "seems uncertain."

## Output shape

- **Verdict:** holds / caveats / doesn't-hold.
- **Strongest objection:** the one thing most likely to be wrong.
- **Alternative explanations:** rivals considered + whether ruled out.
- **Fixes:** what would make the conclusion solid.

## Worked example

> **Claim:** "The onboarding change cut churn 2pp."
>
> **Verdict: holds-with-caveats.**
> **Strongest objection:** the change shipped the same month as a price cut — the price cut
> could explain the churn drop. Was it isolated? If not, the 2pp is confounded.
> **Fix:** compare cohorts unaffected by the price change, or a holdout.

## Related

- `analysis-qa-checklist` (skill) — the mechanical checks alongside this logic review.
- `analysis-assumptions-log` (skill) — the assumptions this attacks.
- `what-if-scenario` (skill) — test the rival explanation quantitatively.
