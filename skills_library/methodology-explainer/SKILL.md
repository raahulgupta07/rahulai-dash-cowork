---
name: methodology-explainer
description: Explain HOW an analysis was done, pitched at the reader's level — from a one-line gloss for an executive to a full method for a peer analyst. Builds trust by making the approach transparent and defensible without drowning the reader. The "how did you get this" answer, tuned to who's asking.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger: "how did you calculate this / what's the method / walk me through it / is this
  rigorous". Adjust depth to the audience — gloss for leadership, full recipe for a technical
  reviewer.
---

# methodology-explainer

Trust in a number comes from being able to see how it was made. This skill explains the
method at the RIGHT depth — enough that the reader can judge its soundness, not so much they
stop reading. Transparency calibrated to the audience.

## The method

1. **Read the audience.** Executive → one line ("we compared this quarter to last, adjusting
   for seasonality"). Analyst → the full recipe (data, transforms, formula, tests).
2. **State the approach in order.** What data, what was included/excluded, the key
   calculation, any statistical method, and why each choice.
3. **Justify the load-bearing choices.** The definition, the window, the test — why they're
   appropriate, not just what they were.
4. **Name the limitations.** What the method can't tell you — the honest boundary.

## Interpretation rules (guardrails)

- **Depth matches the reader.** Over-explaining to a leader and under-explaining to an
  analyst both fail. Ask or infer the level.
- **Justify, don't just describe.** "Used median because the distribution is skewed" beats
  "used median."
- **Own the limits.** A method's boundaries are part of its credibility, not a weakness to
  hide.
- **Plain first, technical on request.** Start accessible; offer to go deeper.

## Output shape

- **In brief:** the approach in one line (for anyone).
- **The method:** data → inclusions → calculation → any test, at the reader's depth.
- **Limits:** what this method can't answer.

## Worked example

> **User (analyst):** "How did you get the 2pp churn reduction?"
>
> **Method:** compared churn for cohorts before/after the onboarding change, same 30-day
> window, excluding trials. Used a logistic model to control for plan tier and tenure;
> the ~2pp effect is significant at p<0.05.
> **Limits:** observational, not a randomized test — controls reduce but don't eliminate
> confounding. A holdout test would confirm.

## Related

- `technical-to-business-translator` (skill) — the executive-depth version.
- `analysis-documentation` (skill) — the written, reproducible record.
- `analysis-assumptions-log` (skill) — the choices this justifies.
