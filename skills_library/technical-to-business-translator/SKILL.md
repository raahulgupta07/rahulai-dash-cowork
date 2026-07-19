---
name: technical-to-business-translator
description: Reframe a technical finding for a business audience — strip the method/jargon, lead with the impact, tie it to goals and money. Turns "the p-value was 0.03 on the churn regression" into "we're confident this change reduces churn ~2%, worth ~$400K/yr." The register-shift skill.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger when the answer is going to a non-technical reader, or on request: "explain this
  to the business / no jargon / what does this mean for us / put it in business terms".
  Auto-apply whenever the audience isn't technical.
---

# technical-to-business-translator

Technical accuracy delivered in technical language lands as noise for a business audience.
This skill keeps the accuracy but changes the register — impact-first, jargon-out, tied to
what the reader cares about.

## The method

1. **Lead with the business impact.** The consequence, in their terms (revenue, cost, risk,
   time), before any method.
2. **Translate each technical term.** "statistically significant" → "we're confident it's
   real, not noise"; "correlation 0.8" → "they move together closely"; "cohort" → "the
   group of customers who joined in X".
3. **Drop what they don't need.** The model, the SQL, the CI math — reference it's rigorous,
   don't recite it.
4. **Anchor to a goal.** Connect the finding to a target, KPI, or decision they own.

## Interpretation rules (guardrails)

- **Accuracy survives translation.** Simplify language, never distort the claim or its
  uncertainty.
- **Impact, not method, leads.** They want "so what", then "how sure", then optionally "how".
- **Money/time/risk beats abstractions.** Quantify in units they act on.
- **Keep the honesty.** Translate confidence too — "likely" vs "certain" — don't launder
  uncertainty out.

## Output shape

- **Business impact:** the so-what in their units (1-2 lines).
- **Confidence:** how sure, in plain words.
- **Detail on request:** "the method behind this is rigorous — happy to go deeper."

## Worked example

> **Technical:** "Logistic regression, coefficient significant at p<0.05, ~2pp churn
> reduction from the onboarding change."
>
> **Business:** **The new onboarding looks like it cuts churn by about 2 points — roughly
> $400K in retained revenue a year.** We're statistically confident it's a real effect, not
> chance. Happy to walk through the method if useful.

## Related

- `insight-synthesis` (skill) — the so-what this reframes.
- `methodology-explainer` (skill) — for when they DO want the method, at their level.
- `executive-summary-generator` (skill) — the leadership-length version.
