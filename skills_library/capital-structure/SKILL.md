---
name: capital-structure
when: on_intent
description: Analyse the City Holdings group capital structure for investor relations / capital markets — debt/equity mix, WACC, leverage and refinancing options — the funding view management and lenders use to plan capital. Real numbers only, MMK, period-stated, assumptions flagged.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about "capital structure / debt-equity mix / gearing / WACC / cost of
  capital / leverage / refinancing options / debt maturity profile / how the group is funded". Data
  needed: debt schedule (amount, rate, maturity), equity/market cap, EBITDA, tax rate. Output: a capital
  structure analysis (mix, WACC, leverage, refinancing options) for the board or investors.
---

# capital-structure

How the group is funded — the mix of debt and equity — sets its cost of capital, its risk and its capacity
to invest and pay dividends. This skill analyses the City Holdings group capital structure: the debt/equity
split, the blended cost of capital, the leverage position against covenants, and the refinancing choices
ahead. It matters at group level because capital is raised and allocated centrally across the operating
companies, and lenders assess the consolidated position.

## The method

1. **Capital mix.** Total debt and total equity (book and, if listed, market) → debt/equity ratio and
   gearing = net debt / (net debt + equity). Split debt by fixed/floating and currency (kyat vs FX).
2. **Leverage.** Net debt = total debt − cash; **leverage = net debt / EBITDA**; interest cover =
   EBITDA / interest. Compare each to covenant limits and state headroom.
3. **WACC.** WACC = E/V × Re + D/V × Rd × (1 − tax). Cost of equity Re via CAPV (risk-free + β × equity
   premium) or a stated hurdle; cost of debt Rd = weighted average borrowing rate. Show the workings.
4. **Maturity profile.** Debt due by year (< 1yr, 1–2yr, 2–5yr, > 5yr); flag any concentration or near-term
   wall.
5. **Refinancing options.** For maturing/expensive debt, lay out the choices — refinance, extend, term-out,
   equity raise, or repay from cash — with the indicative rate and leverage impact of each.

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated** — the debt schedule must tie to the balance sheet.
- **Leverage = net debt / EBITDA** and interest cover shown against actual covenant limits, not generic ones.
- **WACC assumptions flagged** — Re, β, risk-free and the equity premium are estimates; state each.
- **Never fabricate a rate or a covenant** — use the actual facility terms; mark unknowns open.
- **Distinguish kyat vs FX debt** — FX exposure is a real risk for a Myanmar group with imported inputs.

## Output shape

- **Capital mix + leverage table** — D/E, gearing, net debt/EBITDA, interest cover vs covenant.
- **WACC calculation** with each component shown.
- **Maturity profile** — debt by year, concentration flagged.
- **Refinancing options** — each with rate and leverage impact.
- Hand off to `deck-pro`/`investor-deck` (capital slides) or `pdf-report` (board paper); model via `excel-workbook`.

## Worked example

> **City Holdings — Capital Structure, FY26, MMK:**
> Total debt **129.6bn** (68% floating, 22% FX-denominated) · Cash 41.2bn → **net debt 88.4bn**. Equity
> (book) 203.4bn → D/E **0.64×**, gearing **30.3%**. **Leverage 1.4× EBITDA**, interest cover **9.4×**
> (covenant ≤ 3.0× / ≥ 3.0× — comfortable). **WACC ≈ 15.3%** = 61% equity × 18.5% Re + 39% debt × 11.0% ×
> (1 − 0.22). Maturity: **34bn due < 1yr** (a 22bn syndicated facility). **Option:** term-out the 22bn to
> 5yr at ~12% lifts leverage to ~1.5× but removes the near-term wall — recommended over a cash repayment
> that would strain working capital. (β/equity-premium are estimates.)

## Related

- `dividend-analysis` (skill) — distribution capacity constrained by this leverage.
- `shareholder-return` (skill) — ROIC vs WACC value-creation test uses this cost of capital.
- `liquidity-forecast` (skill) — the cash runway behind the refinancing choice.
