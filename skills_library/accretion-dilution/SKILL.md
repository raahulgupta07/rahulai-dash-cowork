---
name: accretion-dilution
when: on_intent
description: Accretion/dilution analysis for an M&A deal — build pro-forma combined EPS under cash/stock/mixed consideration and compare to the acquirer's standalone EPS. Produces accretion/dilution %, the cash-vs-stock breakeven, and the synergies needed to break even.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "is the deal accretive or dilutive / what does it do to EPS / can we
  afford this in stock vs cash / how much synergy to break even / pro-forma EPS". Needs acquirer net
  income & shares, target net income, offer price, consideration mix (cash/stock), interest rate on
  new debt, tax rate, and expected synergies. Produces PF EPS, accretion %, and breakeven levers.
---

# accretion-dilution

Does buying this target make the acquirer's earnings per share go up or down? You combine the two companies' net incomes, subtract the after-tax financing cost of the deal (interest on new debt, and/or new shares issued for stock consideration), divide by the pro-forma share count, and compare that pro-forma EPS to the acquirer's standalone EPS. Accretive = EPS rises (good optics); dilutive = EPS falls. It's a first-screen affordability test, not a value test.

## The method

1. **Consideration:** `offer equity value = offer price × target shares`. Split into `cash portion` and `stock portion` per the mix.
2. **New shares issued (stock portion):** `new shares = stock portion / acquirer share price`.
3. **Financing costs (after tax):**
   - New debt (funds the cash portion): `after-tax interest = cash portion × Kd × (1 − tax)`.
   - Forgone interest on cash used from balance sheet: `× yield × (1 − tax)`.
4. **Pro-forma net income:** `PF NI = acquirer NI + target NI + after-tax synergies − after-tax new interest − forgone interest`. (Optionally less after-tax incremental D&A from the step-up — see `pro-forma-consolidation`.)
5. **Pro-forma shares:** `PF shares = acquirer shares + new shares issued`.
6. **Pro-forma EPS:** `PF EPS = PF NI / PF shares`.
7. **Accretion/dilution:** `accretion% = (PF EPS − standalone EPS) / standalone EPS`. Positive = accretive, negative = dilutive.
8. **Breakeven synergies:** solve for the after-tax synergy S that sets `PF EPS = standalone EPS`: `S = standalone EPS × PF shares − (acquirer NI + target NI − after-tax new interest)`. Report pre-tax as `S/(1−tax)`.
9. **Cash-vs-stock breakeven:** the rough rule — an all-stock deal is accretive when `acquirer P/E > target P/E paid` (buying cheaper earnings than your own). All-cash is accretive when `target earnings yield (1/PE paid) > after-tax cost of debt`.

## Interpretation rules (guardrails)

- **Accretion ≠ value creation.** A deal can be EPS-accretive and still destroy value (overpaying in cheap debt lifts EPS but raises risk). Say so.
- **After-tax everything** — interest and synergies both flow at `(1 − tax)`. A common error is netting pre-tax interest against after-tax income.
- **P/E rule of thumb:** stock deal accretive iff acquirer's P/E > the P/E it pays for the target; state both.
- **Include new-share dilution** from stock consideration in the share count — forgetting it flatters the result.
- **Real numbers, one currency.** Flag the interest rate, synergy, and tax assumptions explicitly.
- **No circular EPS** — don't let the offer price depend on the pro-forma EPS it produces.

## Output shape

- Hand off to `excel-workbook` — the PF EPS bridge with a cash/stock-mix sensitivity table and the breakeven-synergy line.
- Hand off to `deck-pro` — the "accretive by X%" headline slide.

## Worked example

> **Acquirer:** NI 500, shares 250 → standalone EPS **2.00**, price 30 (P/E 15). **Target:** NI 120, offer equity value 1,800.
> **All-stock:** new shares = 1,800/30 = 60 → PF shares 310. PF NI = 500 + 120 = 620 → PF EPS = 620/310 = **2.00** → accretion **0%** (target P/E paid = 1,800/120 = 15 = acquirer P/E → exactly neutral).
> **All-cash at Kd 6%, tax 25%:** after-tax interest = 1,800 × 0.06 × 0.75 = 81. PF NI = 500 + 120 − 81 = 539; PF shares 250 → PF EPS = **2.156** → accretion = (2.156−2.00)/2.00 = **+7.8%** (cash+cheap debt beats issuing 15× equity).
> **Breakeven synergy (all-stock):** need PF EPS 2.00 already met, so 0; if instead paying 2,100 all-stock (70 new shares, PF 320), PF EPS = 620/320 = 1.9375 → dilutive 3.1%, breakeven after-tax synergy = 2.00×320 − 620 = **20** (pre-tax 20/0.75 = **26.7**).

## Related

- `pro-forma-consolidation` (skill) — supplies step-up D&A and the combined balance sheet.
- `synergy-analysis` (skill) — sizes and phases the synergies this test consumes.
- `precedent-transactions` (skill) — checks the offer price this analysis assumes.
