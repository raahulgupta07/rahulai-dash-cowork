---
name: analysis-assumptions-log
description: Track every assumption and judgment call made during an analysis — which definition, which filter, what was held constant, what was inferred — so results can be scrutinized and the analysis defended. The audit trail of decisions behind a number.
version: 1
scope: org
category: Documents
when_to_use: >
  Maintain continuously during any multi-step analysis, and surface on request: "what did
  you assume / what are the caveats / defend this number / what could change this". Pairs
  with any diagnostic, forecast, or what-if where choices drive the outcome.
---

# analysis-assumptions-log

Numbers are only as defensible as the assumptions behind them. This skill logs each
judgment call as it's made, so when someone challenges the result the answer is "here's
exactly what we assumed and why", not a scramble to reconstruct.

## The method

1. **Capture at the moment of choice.** Every time the analysis picks a definition, a
   filter, a date window, an imputation, or holds something constant — log it.
2. **Record the alternative.** What else could have been chosen, and why this one.
3. **Rate the sensitivity.** Would a different choice change the conclusion a little or a
   lot? High-sensitivity assumptions get flagged.
4. **Surface the load-bearing ones.** When presenting, lead with the assumptions that most
   affect the result, not the trivial ones.

## Interpretation rules (guardrails)

- **Log the choice AND its impact.** "Excluded refunds (−3%)" beats "excluded refunds".
- **Flag high-sensitivity assumptions loudly.** If flipping one changes the headline,
  that's a caveat, not a footnote.
- **Distinguish assumption from fact.** Inferred/assumed values are marked as such.
- **Keep it lean.** The log serves the reader — surface the few that matter, store the rest.

## Output shape

- **Assumptions:** each as choice · alternative · sensitivity (low/high).
- **Load-bearing:** the 1-3 that could change the conclusion, called out.

## Worked example

> **For "Digital is our best channel":**
> - Defined "best" as success RATE, not volume [high — by volume, Phone wins].
> - Excluded calls under 10s as misdials [low].
> - Held channel mix constant [medium].
> **Load-bearing:** the "best = rate" definition — say so, since by volume the answer flips.

## Related

- `analysis-documentation` (skill) — the full write-up this feeds.
- `what-if-scenario` (skill) — tests the high-sensitivity assumptions.
- `analysis-qa-checklist` (skill) — the pre-delivery gate that checks these.
