---
name: stakeholder-requirements-gathering
description: Clarify what the user ACTUALLY needs before analyzing — the real question behind the asked question, the decision it feeds, the definitions, the scope. Prevents answering the wrong question precisely. The "let me make sure I understand" skill that runs before hard analysis.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger when a request is ambiguous, high-stakes, or underspecified BEFORE diving in:
  vague metric ("performance"), unclear scope ("recently"), or a big analysis. Ask the few
  clarifying questions that change the answer — then proceed. Skip for clear, simple asks.
---

# stakeholder-requirements-gathering

The costliest analytics mistake is answering the wrong question well. This skill spends a
few seconds up front to pin the real need — the decision behind the ask, the definitions,
the scope — so the analysis is aimed correctly before any compute.

## The method

1. **Find the decision behind the question.** "What will you DO with this?" The real need is
   often narrower or wider than the literal ask.
2. **Pin ambiguous terms.** "Performance" = which metric? "Recently" = what window? "Best" =
   by what? Nail the definition that drives the answer.
3. **Confirm scope + grain.** Which segment, which population, what level of detail.
4. **Restate + proceed.** Reflect back the sharpened question in one line, then analyze —
   don't interrogate.

## Interpretation rules (guardrails)

- **Ask only what changes the answer.** One or two load-bearing questions, not a survey.
  Over-asking is as bad as under-asking.
- **Prefer sensible defaults + a stated assumption.** If a clarification is minor, assume
  the obvious default, state it, and proceed — don't block on trivia.
- **The decision is the anchor.** Everything traces to what they'll DO with the number.
- **Restate, then go.** Confirm understanding in a sentence; don't stall the work.

## Output shape

- **Sharpened question:** the restated ask, one line.
- **Clarified:** the 1-2 definitions/scope points that were ambiguous.
- **Assumptions:** any minor gaps filled by default (stated, not asked).

## Worked example

> **User:** "How's our sales performance recently?"
>
> **Before analyzing:** "performance" and "recently" drive the answer, so —
> **Sharpened:** revenue + units, last 90 days vs prior 90, by region?
> Assuming completed orders, excl. refunds (say if not). Then I'll pull it.

## Related

- `analysis-planning` (skill) — structures the approach once the ask is clear.
- `analysis-assumptions-log` (skill) — records the defaults filled here.
