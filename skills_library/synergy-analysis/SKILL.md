---
name: synergy-analysis
when: on_intent
description: Synergy valuation for an M&A deal — size cost and revenue synergies, phase them in over a ramp, net out integration costs, and compute the NPV of net synergies as a share of the deal value. Produces a phased synergy schedule and an NPV / % -of-deal figure.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "how much synergy is in this deal / value the cost savings / what are
  revenue synergies worth / net of integration costs / synergy NPV / are synergies enough to justify
  the premium". Needs run-rate cost and revenue synergy estimates, a phasing/ramp schedule,
  integration (one-time) costs, tax rate, discount rate, and the deal value. Produces phased annual
  net synergies, their NPV, and NPV as % of deal value / premium.
---

# synergy-analysis

Synergies are the extra value from combining two companies that neither could get alone — and they're what justifies paying a control premium. You size them (cost savings + revenue uplift), phase them in realistically (they never arrive at 100% on day one), subtract the one-time integration cost to capture them, tax-effect the result, and discount to an NPV. The headline test: does the NPV of net synergies cover the premium paid?

## The method

1. **Run-rate synergies (steady state):**
   - Cost synergies: headcount, procurement, facilities, overlapping systems → `annual pre-tax cost synergy`.
   - Revenue synergies: cross-sell, pricing, distribution → `incremental revenue × contribution margin`. Haircut these hard (they're softer than cost synergies).
2. **Phasing / ramp:** apply a realization curve, e.g. year 1 = 30%, year 2 = 60%, year 3+ = 100% of run-rate. `realized_t = run-rate × ramp%_t`.
3. **Integration costs:** one-time cash costs to achieve synergies (severance, systems, rebranding), typically front-loaded — often quoted as ~1–2× the year-1 run-rate. Subtract in the year incurred.
4. **Net after-tax synergy per year:** `net_t = (realized synergy_t − integration cost_t) × (1 − tax)`.
5. **NPV of net synergies:** `NPV = Σ_t net_t / (1+r)^t + PV(terminal)`, where the terminal capitalizes the perpetual run-rate: `terminal = run-rate×(1−tax)/(r − g)`, discounted back. Use the acquirer's WACC (or deal-specific rate) for r.
6. **As a share of the deal:** `synergy % of deal = NPV / deal EV`; `premium coverage = NPV / (premium paid)`, where `premium paid = offer equity − unaffected equity value`.

## Interpretation rules (guardrails)

- **Cost > revenue in credibility.** Weight cost synergies near-certain, revenue synergies heavily discounted or excluded from the base case — call it out.
- **Never 100% in year 1.** A ramp is mandatory; instant full realization is a red flag.
- **Integration costs are real and up-front** — a synergy number gross of integration cost overstates value.
- **After-tax, discounted** — run-rate pre-tax synergies are not the value; the NPV of the phased, taxed, net stream is.
- **Terminal needs `g < r`** (same discipline as any Gordon growth).
- **State every assumption** (run-rate, ramp %, integration multiple, tax, r) and cite management guidance vs. analyst estimate. Synergies are the most-abused number in a deal — flag optimism.

## Output shape

- Hand off to `excel-workbook` — the phased synergy schedule (run-rate × ramp − integration, after-tax, discounted) with NPV and %-of-deal.
- Hand off to `deck-pro` — the synergy bridge/waterfall slide.

## Worked example

> **Run-rate:** cost 80 + revenue 20 (after margin) = **100 pre-tax**. Ramp 30/60/100/100/100%. Integration cost 120 in year 1. Tax 25%, r 10%, terminal g 2%.
> Realized: 30, 60, 100, 100, 100. Net pre-tax: (30−120)=−90, 60, 100, 100, 100. After-tax (×0.75): −67.5, 45.0, 75.0, 75.0, 75.0.
> Discount (DF 0.909/0.826/0.751/0.683/0.621): −61.4, 37.2, 56.3, 51.2, 46.6 → explicit PV = **129.9**.
> Terminal = 100×0.75/(0.10−0.02) = 75/0.08 = 937.5; ×DF₅ 0.621 = **582.2**. **NPV ≈ 712**.
> Deal EV 1,470, premium paid = 1,270 − 800 = 470 → synergy NPV covers **712/470 = 1.5×** the premium — the deal creates value even before revenue synergies are believed.

## Related

- `accretion-dilution` (skill) — consumes the after-tax synergy stream in PF EPS.
- `dcf-valuation` (skill) — same discounting mechanics; can value the combined entity with synergies in.
- `scenario-engine` (skill) — flexes synergy realization across bull/base/bear.
