---
name: analysis-retrospective
description: After an analysis is delivered, capture what worked, what didn't, and what to reuse — the method worth repeating, the dead ends to avoid, the definition that caused confusion. Feeds the org's learning so the next similar analysis is faster and better. The "what did we learn" skill that powers skill induction.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger after a substantial analysis concludes, or on request: "retro / what did we learn /
  what would we do differently / capture this for next time". The reflection step that turns
  one analysis into reusable capability.
---

# analysis-retrospective

Every analysis teaches something the next one could reuse — but only if it's captured. This
skill runs the short retro: what worked, what to avoid, what to standardize — feeding the
platform's memory and, over time, the skill library itself.

## The method

1. **What worked.** The method, query, or framing that produced the insight — the reusable
   pattern.
2. **What didn't.** The dead ends, the wrong turns, the wasted queries — so they're avoided
   next time.
3. **What confused.** The ambiguous definition, the missing data, the mis-scoped question —
   the friction to fix upstream.
4. **What to standardize.** If a pattern recurred, propose it as a reusable asset — a
   governed metric, a saved query, or a candidate SKILL.
5. **Persist.** Store to memory (`remember`); flag recurring patterns for skill induction.

## Interpretation rules (guardrails)

- **Reusable patterns, not a diary.** Capture what the NEXT analysis can use, not a play-by-
  play.
- **Recurrence → asset.** A method used 3+ times is a candidate skill/metric — surface it
  for the Foundry, don't let it stay tacit.
- **Fix the upstream cause.** If a definition confused, the retro output is a semantic-layer
  fix, not just a note.
- **Lean + honest.** A few real lessons beat a long bland list; record failures too.

## Output shape

- **Worked / didn't / confused:** the three lists, short.
- **Standardize:** any pattern worth turning into a metric/query/skill.
- **Persisted:** stored to memory + flagged for induction if recurring.

## Worked example

> **After the Q2 churn deep-dive:**
> - **Worked:** contribution-ranking by tier nailed the driver fast — reuse for any "why
>   did X move" question.
> - **Didn't:** started with absolute counts, misleading; switched to rates.
> - **Confused:** "churn" was defined two ways across teams — reconcile once, govern it.
> - **Standardize:** propose a governed `churn_rate` metric + a "churn deep-dive" pattern.
> - Flagged the recurring "why did X move" pattern for skill induction.

## Related

- `decision-memory` (skill) — persists the lessons for recall.
- `metric-reconciliation` / `semantic-model-builder` (skills) — fix the confusions found.
- The Skill Foundry — recurring patterns flagged here become induced skills.
