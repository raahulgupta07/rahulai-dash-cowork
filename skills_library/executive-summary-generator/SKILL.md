---
name: executive-summary-generator
description: Compress a complex analysis into a concise, executive-ready summary — the bottom line, the 2-3 findings that matter, the recommendation, and the ask — in the order a busy leader reads. Bottom-line-up-front, no jargon, quantified. The "give me the leadership version" skill.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger: "exec summary / bottom line / summarize for leadership / TL;DR / one-pager /
  what do I tell the board". Also offer after a long analysis or before a deck/report goes up.
---

# executive-summary-generator

Leaders read the first two lines and decide whether to read more. This skill front-loads
the conclusion and the ask, strips the method, and quantifies the stakes — so the summary
drives a decision, not a re-read.

## The method — bottom-line-up-front

1. **The bottom line first.** One sentence: the conclusion + the number. Not "we analyzed
   X" — the ANSWER.
2. **Why it matters.** The business stake in money/risk/goal terms.
3. **The 2-3 findings that support it.** Only the ones that change the decision; each one
   line, quantified.
4. **The recommendation.** What you're advising, concretely.
5. **The ask.** The decision or resource needed from the reader.

## Interpretation rules (guardrails)

- **Conclusion before evidence.** Executives get the answer first; detail is optional depth
  below, not a build-up.
- **No method, no jargon.** They don't need the SQL or the model — they need the so-what.
- **Quantify every claim.** "Big opportunity" → "≈ $1.2M/yr." Vague = ignored.
- **Three findings max.** More dilutes; pick the decision-changing ones.
- **State confidence.** If it hinges on an assumption, one honest line — don't oversell.

## Output shape

- **Bottom line:** conclusion + number (1 sentence).
- **Why it matters:** the stake (1 line).
- **Findings:** 2-3 bullets, quantified.
- **Recommendation + ask:** what to do, what you need.

## Worked example

> **Bottom line:** Reallocating call volume to Digital lifts overall success rate from
> 63% to ~66% — worth ≈ $1.2M in annual conversions.
> **Why it matters:** hits the FY conversion target with no headcount add.
> **Findings:** Digital converts 13pts higher · it gets the least volume · capacity exists.
> **Recommendation:** shift 1,000 Phone calls/mo to Digital over Q3.
> **Ask:** approve the routing change + a 2-week pilot.

## Related

- `insight-synthesis` (skill) — the findings this ranks and compresses.
- `recommend-actions` (skill) — the recommendation this summarizes.
- `deck-pro` (skill) — when the summary becomes a slide.
