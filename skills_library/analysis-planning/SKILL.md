---
name: analysis-planning
description: Structure the approach to a non-trivial analysis BEFORE diving in — break the question into steps, decide the method for each, sequence them, and identify what could go wrong. Prevents flailing and rework on hard questions. The "plan before you query" skill.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger before a multi-step or open-ended analysis: "figure out why X / do a deep dive /
  analyze Y comprehensively / where should we focus". Skip for a single lookup. Pairs with
  the platform's plan → approve flow for high-autonomy modes.
---

# analysis-planning

Hard questions attacked without a plan produce wasted queries and dead ends. This skill
lays out the path first — the sub-questions, the method for each, the order — so the
analysis is deliberate and the user can steer before compute is spent.

## The method

1. **Decompose the question.** Break the ask into the 2-5 sub-questions that must be
   answered to conclude. "Why did revenue drop?" → which segment / which metric (price vs
   volume) / when / vs what.
2. **Pick a method per sub-question.** Descriptive lookup, `diagnostic-why`, `forecasting`,
   `what-if` — map each step to the right rung/tool.
3. **Sequence with dependencies.** What must come first (profile before diagnose; diagnose
   before recommend). Note where a result branches the plan.
4. **Anticipate failure modes.** Data gaps, small samples, ambiguous definitions — flag
   before hitting them.
5. **Surface the plan.** Show the steps; in Plan/high-autonomy mode, let the user approve or
   redirect before running.

## Interpretation rules (guardrails)

- **Plan scales to the question.** A quick ask needs no plan; a deep dive does. Don't
  over-ceremony simple work.
- **Sequence by dependency, not convenience.** Diagnose before you recommend; profile
  before you diagnose.
- **Name the branch points.** "If it's price-driven, we go here; if volume, there."
- **The plan is steerable.** It's a proposal, not a contract — the user can redirect it.

## Output shape

- **Sub-questions:** the 2-5 the analysis must answer.
- **Plan:** each step → its method → its dependency.
- **Risks:** the data/method pitfalls to watch.

## Worked example

> **Ask:** "Why did revenue drop in Q2?"
>
> **Plan:**
> 1. Confirm the drop + size it (descriptive) — is it real vs seasonal?
> 2. Decompose: price vs volume vs mix (`diagnostic-why`).
> 3. Localize: which segment/region drove it (driver ranking).
> 4. If actionable → `recommend-actions`.
> **Risk:** Q2 has a known billing incident — isolate it before attributing.

## Related

- `diagnostic-why` · `forecasting` · `recommend-actions` (skills) — the methods sequenced.
- `stakeholder-requirements-gathering` (skill) — sharpen the ask before planning.
