---
name: what-if-scenario
description: Answer hypothetical / simulation questions — "what if we shift X", "what happens if Digital grows 10%", "how many more do we need to hit target", "best/worst case". Perturb one or more inputs, re-project the metric, and bound the outcome. This is scenario simulation — the "test before you commit" rung.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on hypothetical intent: "what if / suppose / assume / if we / how much would /
  to reach X we'd need / best case / worst case / sensitivity". Distinct from forecasting
  (which projects the CURRENT trend) — here the user CHANGES an input and wants the effect.
---

# what-if-scenario

Forecasting says where the trend lands if nothing changes. What-if says **where it lands if
you change something** — "if Digital +10%, success rate → 65.8%." Lets the user test a lever
before committing (the input to `recommend-actions`).

## The method

1. **Establish the baseline.** Get the current metric and the relationship you'll flex —
   usually from `diagnostic-why` (driver contributions) or `forecasting` (the trend line).
   You cannot simulate without a grounded baseline.

2. **Identify the lever(s) the user is changing** and by how much. Map the lever to the
   metric through the observed relationship, not a made-up elasticity:
   - reallocation → move volume between members at their OBSERVED conversion rates.
   - growth/decline → scale a member and recompute the aggregate.
   - target-solve → invert: "to hit T, member X must reach Y" (solve for the input).

3. **Re-project and BOUND it.** Give the point outcome AND a range, because the underlying
   rates carry uncertainty. Run at least a plausible **low / base / high** on the key
   assumption. A single scenario number is overconfident.

4. **State every assumption explicitly.** Which rates you held fixed, what you flexed, what
   you assumed independent. Scenarios are only as good as their stated premises.

## Interpretation rules (guardrails)

- **Use observed rates, not invented elasticities.** Move volume at the conversion rates the
  data actually shows; never assume a lift the history doesn't support.
- **Watch interaction effects.** Flexing one member can change others (cannibalisation,
  capacity limits). Note when independence is a simplifying assumption.
- **Respect bounds.** Rates ∈ [0,100%], counts ≥ 0, capacity caps. A scenario that breaks a
  bound is invalid — clip and flag it.
- **Always low/base/high.** Never present a point scenario as a fact.
- **Label it a simulation.** "Projected, assumes …" — not a measured result.

## Output shape

- **Headline:** the base-case outcome of the change, one line.
- **Range:** low / base / high on the key assumption.
- **Assumptions:** what was flexed, what was held.
- **Handoff:** if favourable, offer `recommend-actions` to make it a plan; if target-solve,
  state the required input.

## Worked example

> **User:** "What if we grow Digital 10%?"
> *(baseline: Digital 7,400 calls at ~68% success; total success rate 63.3%)*
>
> **Answer:**
> **Growing Digital 10% lifts overall success rate to ~65.8% (base case).**
> Adding ~740 Digital calls at Digital's observed 68% success, holding other channels flat:
> - low **65.1%** · base **65.8%** · high **66.4%** (Digital success 64–72%)
>
> **Assumptions:** other channels unchanged, Digital converts at its current rate, capacity
> exists for +740. *Projected simulation. Want this turned into an action plan?*

## Related

- `diagnostic-why` (skill) — supplies the member conversion rates you flex.
- `forecasting` (skill) — the no-change baseline this perturbs.
- `recommend-actions` (skill) — turns a favourable scenario into a committed move.
