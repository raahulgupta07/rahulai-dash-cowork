---
name: lbo-model
when: on_intent
description: Leveraged-buyout model for an M&A target — build sources & uses, a debt paydown schedule off free cash flow, an exit on an EBITDA multiple, and compute the sponsor's IRR and MOIC. Produces the returns analysis and the max-price-to-hit-target-IRR sensitivity.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "run an LBO / what IRR / MOIC / how much can a PE buyer pay / sponsor
  returns / leveraged buyout / debt paydown". Needs entry EBITDA & multiple, debt capacity/terms,
  a free-cash-flow forecast, exit multiple, and hold period. Produces sources & uses, annual debt
  schedule, exit equity, IRR, MOIC, and a returns sensitivity grid.
---

# lbo-model

Value the target through a financial sponsor's eyes: how much return does a PE buyer earn if it funds the purchase mostly with debt, uses the company's cash flow to pay that debt down over a ~5-year hold, then sells? You build sources & uses at entry, sweep free cash flow against the debt each year, exit on an EBITDA multiple, and back into the sponsor's IRR and MOIC. The LBO also sets a value *floor* — the max price a leveraged buyer can pay and still hit its return hurdle.

## The method

1. **Entry enterprise value:** `entry EV = entry EBITDA × entry multiple`.
2. **Sources & uses:** uses = entry EV + fees; sources = new debt (× turns of EBITDA per tranche) + **sponsor equity (the plug)**: `sponsor equity = entry EV + fees − total debt raised`.
3. **Debt schedule per year:** `interest_t = beginning debt × rate`; `FCF available for debt = EBITDA − cash interest − taxes − CapEx − ΔNWC`; `mandatory + cash-sweep paydown` reduces debt: `ending debt_t = beginning debt_t − paydown_t` (floored at 0).
4. **Exit:** `exit EV = exit EBITDA × exit multiple` (exit EBITDA from EBITDA growth over the hold). `exit equity = exit EV − net debt at exit`.
5. **Returns:**
   - `MOIC = exit equity / sponsor equity` (multiple of invested capital).
   - `IRR = (MOIC)^(1/n) − 1` for a single entry outflow and single exit inflow over n years; for interim dividends/recaps, solve `0 = Σ CF_t/(1+IRR)^t` (the cash-flow IRR).
6. **Value drivers (returns bridge):** decompose MOIC into EBITDA growth, multiple expansion/contraction, and debt paydown (deleveraging) — the three levers of LBO return.
7. **Max-price sensitivity:** solve for the entry multiple/price that yields the hurdle IRR (e.g. 20–25%); tabulate IRR across entry × exit multiple.

## Interpretation rules (guardrails)

- **Equity is the plug** — sponsor equity = EV + fees − debt raised; never hard-code it independently of the debt.
- **Leverage cuts both ways** — more debt lifts IRR but raises default risk; check the debt is serviceable (interest coverage `EBITDA/interest` comfortably > 1, leverage within lender limits).
- **Cash-flow IRR for multi-flow deals** — the `MOIC^(1/n)−1` shortcut only holds for a single in/single out; dividends/recaps require the full XIRR.
- **Multiple expansion is not a strategy** — a base case that assumes exit multiple > entry multiple is optimistic; default to exit = entry and flag any expansion.
- **`ending debt ≥ 0`** — the sweep can't over-pay debt; excess FCF builds cash.
- **Real numbers, one currency.** State entry/exit multiples, rate, hold, and CapEx assumptions; cite debt terms.

## Output shape

- Hand off to `excel-workbook` — sources & uses, the year-by-year debt schedule, exit, and the IRR/MOIC sensitivity grid.
- Hand off to `deck-pro` — the returns-bridge slide (EBITDA growth / multiple / deleveraging).

## Worked example

> **Entry:** EBITDA 150 × 8.0 = **EV 1,200**. Debt raised = 4.0× = 600; fees 0 → **sponsor equity = 600**.
> Over 5 years the company pays down 250 of debt (FCF sweep) → **net debt at exit = 350**. EBITDA grows 150 → 200.
> **Exit:** EV = 200 × 8.0 = 1,600 (exit = entry multiple, conservative). Exit equity = 1,600 − 350 = **1,250**.
> **MOIC = 1,250 / 600 = 2.08×**; **IRR = 2.08^(1/5) − 1 = 15.8%**. Returns bridge: EBITDA growth (+50 × 8× = 400) and deleveraging (+250) drive the gain, multiple flat. To reach a 20% IRR the sponsor needs either a lower entry multiple (~7.2×) or more EBITDA growth — that's the max-price test.

## Related

- `pro-forma-consolidation` (skill) — shares the sources & uses and opening balance sheet.
- `dcf-valuation` (skill) — the strategic-buyer intrinsic counterpart.
- `methodology-checker` (skill) — checks debt never goes negative, IRR ties to cash flows, no circular interest.
