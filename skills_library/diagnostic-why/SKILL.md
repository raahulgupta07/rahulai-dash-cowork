---
name: diagnostic-why
description: Explain WHY a metric moved. When the user asks "why did X go up/down", "what drove the change", "what's behind the drop/spike", or reacts to a number with surprise — don't just re-report the number. Decompose the metric's change across every dimension, rank the drivers by quantified contribution, and return a short causal narrative. Backs onto the deterministic `explain_drivers` tool for the math.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on diagnostic intent: "why", "what caused / drove / explains", "reason for",
  "what's behind", "how come", "root cause", or a follow-up to a descriptive answer that
  the user questions ("that seems low — why?"). Do NOT trigger for pure "what/how many"
  (that's descriptive) or "what next / forecast" (that's predictive).
---

# diagnostic-why

The single most common gap in analytics: the user gets a number, but not the *reason*.
This skill turns "success rate is 63.3%" into "success fell because the Digital channel
dropped 12 pts, driven by out-of-stock on the top-2 brands." Descriptive → diagnostic.

## The method (attribution, not correlation)

You are decomposing a **measure's change between two windows** into ranked **drivers**.
Follow these steps exactly — this is what makes the answer trustworthy, not a guess.

1. **Pin the measure and the two windows.**
   - Measure = the aggregate the user cares about (e.g. `SUM(successful_calls)`, or a
     ratio like success-rate). Resolve it through the semantic/metrics layer
     (`resolve_metric`) when a governed definition exists — never invent the formula.
   - Windows = current vs a sensible comparison (prior month / prior period / same
     period last year). If the user didn't say, default to the most recent complete
     period vs the one before it, and STATE the choice.

2. **Decompose by every candidate dimension** (call the `explain_drivers` tool — it does
   the governed SQL + row-filter + ranking; do not hand-roll this):
   - It groups the measure by each dimension member for both windows, computes the
     per-member delta, and ranks members by the **size of their contribution** to the
     total change.
   - Candidate dimensions = the low-cardinality categorical columns (channel, brand,
     segment, region, product). Skip IDs, free-text, and high-cardinality keys.

3. **Rank and attribute.** Report the top movers by contribution, each with:
   member · delta · direction · **share of the total change** (e.g. "Digital +500 = 85%
   of the +591 gain"). The share is what makes it causal-grade, not just "these went up."

4. **Narrate in one or two lines.** Lead with the dominant driver, name the mechanism if
   the data supports it (out-of-stock, price, seasonality), and flag concentration risk
   if one member explains most of the move.

## Interpretation rules (guardrails)

- **Attribute to contribution, not just to the biggest absolute number.** A large stable
  member that didn't move is not a driver.
- **Sample floor.** Ignore members with n < 30 in either window — small groups produce
  noisy deltas. Say so if you dropped any.
- **Nulls / blanks / sentinels are not a driver.** Exclude `NULL`, empty, and placeholder
  members from the ranking (or label them explicitly) — never let "NULL" win the analysis.
- **Ratios need care.** For a rate that moved, decompose BOTH the numerator and the
  denominator — a rate can fall because the denominator grew, not because the numerator
  fell. State which.
- **Governed + scoped.** `explain_drivers` already passes every query through the row
  filter (Query Guard) — the user only sees their own rows. Don't bypass it.
- **Don't over-claim causation.** You are attributing *contribution*, not proving cause.
  Use "driven by / associated with", and offer the confirming next step.

## Output shape

- **Headline:** the dominant driver in plain words.
- **Ranked drivers:** top 3 members → delta · direction · % of total change.
- **So-what:** one line — concentration risk, mechanism, or what to watch.
- **Handoff:** if the user is likely to ask "so what do I do", offer the
  `recommend-actions` skill; if "will it continue", offer `forecasting`.

## Worked example

> **User:** "Why did successful calls go up?"
>
> **Skill runs:** measure = `SUM(successful_calls)`, windows = May vs Jun, dimension =
> channel → `explain_drivers`.
>
> **Answer:**
> **The rise was driven almost entirely by the Digital channel.**
> Decomposing the +591 month-over-month gain by channel:
> - **Digital  +500  ↑  (85% of the gain)**
> - Retail   +50   ↑  (8%)
> - Direct   +41   ↑  (7%)
> - Ethical  ~0 (flat)
>
> **So what:** Digital is 85% of the lift and Ethical is flat — success is now
> concentrated in one channel; a Digital dip would hit the whole metric.
> *Want the recommended actions, or a forecast of where this trend lands?*

## Related

- `explain_drivers` (tool) — the deterministic decomposition + ranking this skill calls.
- `resolve_metric` (tool) — governed measure definitions; use before inventing a formula.
- `forecasting` (skill) — "will it continue?" — the predictive follow-up.
- `recommend-actions` (skill) — "what should I do?" — the prescriptive follow-up.
- `anomaly-detection` (skill) — when the trigger is a spike/dip, run this first to confirm
  the move is real before attributing it.
