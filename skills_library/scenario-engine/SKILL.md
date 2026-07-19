---
name: scenario-engine
when: on_intent
description: Scenario and probability-weighting engine for an M&A valuation — run bull/base/bear cases across the underlying valuation skills, probability-weight them into an expected value and price target, and report a conviction level. Wraps DCF, comps, precedents, synergies, and LBO into one decision output.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "run bull/base/bear / what's the expected value / probability-weighted
  price target / what's our conviction / range of outcomes / scenario analysis on the deal". Needs the
  outputs (or drivers) of the underlying valuation skills and a probability for each case. Produces
  per-case values, a probability-weighted value, a price target, an outcome range, and a conviction call.
---

# scenario-engine

No single number survives contact with the future, so this skill runs the valuation under three coherent cases — bull, base, bear — and folds them into one decision. Each case is a self-consistent set of drivers (growth, margin, WACC, exit multiple, synergy realization) fed through the underlying valuation skills; you probability-weight the resulting values into an expected value and a price target, then state how tightly those outcomes cluster (conviction). It's the wrapper that turns a spread of models into a recommendation.

## The method

1. **Define coherent cases.** For each of bull / base / bear, set a *consistent* driver bundle — you can't pair bull revenue with bear margins. Drivers span the sub-skills: DCF (growth, margin, WACC, terminal g), synergies (realization %), exit multiple, etc.
2. **Value each case.** Run each driver bundle through `dcf-valuation` (and cross-check with `comparable-companies` / `precedent-transactions`) → `V_bull`, `V_base`, `V_bear` (per share or equity value).
3. **Assign probabilities:** `p_bull + p_base + p_bear = 1` (they MUST sum to 1). Base usually carries the most weight.
4. **Expected value:** `EV_weighted = p_bull·V_bull + p_base·V_base + p_bear·V_bear`.
5. **Price target:** the weighted value (or the base case, with the weighted value as a cross-check) → the recommended offer/target price.
6. **Dispersion / conviction:** `spread = (V_bull − V_bear) / V_base`. Tight spread + base-heavy probability = HIGH conviction; wide spread or bimodal outcomes = LOW conviction. Optionally compute `σ = √(Σ p_i·(V_i − EV_weighted)²)` and report coefficient of variation `σ/EV_weighted`.
7. **Downside check:** compare `V_bear` to the offer price — if bear < price, quantify the capital at risk.

## Interpretation rules (guardrails)

- **Cases must be internally coherent** — no cherry-picking the best driver from each case. State each bundle.
- **Probabilities sum to exactly 1** and are stated explicitly; don't bury them.
- **Weighted value ≠ certainty** — always report the range (bear→bull), not just the expected value. A 10.30 expected value spanning 6→15 is a different decision than one spanning 9.5→11.
- **Conviction is a function of spread, not confidence in the base case** — a beautiful base case with a terrible bear is still low-conviction.
- **Don't double-count** — if synergies are in the DCF case drivers, don't add the standalone synergy NPV again.
- **Real numbers, one currency.** Every probability and driver is an assumption — flag them and cite the base-case sources.

## Output shape

- Hand off to `excel-workbook` — the scenario matrix (drivers × cases), per-case values, weighting, and conviction.
- Hand off to `deck-pro` — the bull/base/bear tornado or range slide with the price-target callout.

## Worked example

> **Cases (per share):** bull 15.0 (p 0.25), base 10.3 (p 0.50), bear 6.5 (p 0.25).
> Expected value = 0.25×15.0 + 0.50×10.3 + 0.25×6.5 = 3.75 + 5.15 + 1.625 = **10.53/share**.
> Spread = (15.0 − 6.5) / 10.3 = **0.83** (wide). σ = √(0.25·(15−10.53)² + 0.50·(10.3−10.53)² + 0.25·(6.5−10.53)²) = √(4.99 + 0.026 + 4.06) = **3.01**; CV = 3.01/10.53 = **0.29** → MODERATE conviction.
> Price target **~10.50**, range **6.50–15.00**. Downside: at an offer of 10.50 the bear case (6.50) implies ~38% capital at risk — the memo pairs the target with that downside, not just the point.

## Related

- `dcf-valuation` (skill) — the per-case value engine this drives.
- `synergy-analysis` (skill) — supplies the realization driver flexed across cases.
- `methodology-checker` (skill) — verifies probabilities sum to 1 and cases are consistent.
