---
name: dcf-valuation
when: on_intent
description: Discounted-cash-flow valuation for an M&A target — project unlevered free cash flow, discount at WACC, add a terminal value, then bridge enterprise value to equity value and per-share. Produces an intrinsic value with a WACC×growth sensitivity table.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "value this company / build a DCF / what's the intrinsic value /
  what's it worth on a cash-flow basis / discount these cash flows". Needs a revenue+margin forecast
  (or projected EBIT/FCF), a tax rate, WACC (or its components), a terminal assumption (perpetuity g
  or exit multiple), and net debt + share count. Produces enterprise value, equity value, per-share,
  and a sensitivity grid.
---

# dcf-valuation

Intrinsic value from the cash a business will actually throw off. You project unlevered free cash flow (FCF) over an explicit horizon (usually 5–10 years), discount each year at the weighted-average cost of capital, add a terminal value for everything beyond the horizon, and bridge that enterprise value down to what the equity is worth per share. This is the anchor valuation in any M&A memo — comps and precedents triangulate around it.

## The method

1. **Unlevered FCF per year:** `FCF = EBIT×(1−tax) + D&A − CapEx − ΔNWC`. `EBIT×(1−tax)` = NOPAT (unlevered — no interest, so it's capital-structure-neutral). ΔNWC is the increase in net working capital (a use of cash).
2. **Discount factor:** for year t, `DF_t = 1 / (1+WACC)^t`. Discounted FCF = `FCF_t × DF_t`. If cash lands mid-year, use `t−0.5` (mid-year convention).
3. **WACC:** `WACC = (E/V)·Ke + (D/V)·Kd·(1−tax)`, where `V=E+D`, `Ke = Rf + β·ERP` (CAPM), `Kd` = pre-tax cost of debt. Use market (not book) weights.
4. **Terminal value (pick one, at year n):**
   - Gordon growth: `TV = FCF_n×(1+g) / (WACC − g)` — requires `g < WACC` always.
   - Exit multiple: `TV = EBITDA_n × exit_multiple`.
   Then discount it: `PV(TV) = TV × DF_n`.
5. **Enterprise value:** `EV = Σ_t PV(FCF_t) + PV(TV)`.
6. **Equity bridge:** `Equity = EV − net debt + non-operating assets`, where `net debt = total debt − cash`. Subtract minority interest & preferred if present.
7. **Per share:** `price = Equity / diluted shares` (treasury-stock method for options).
8. **Sensitivity:** tabulate per-share across a WACC grid (e.g. ±1.0% in 0.5% steps) × terminal-g (or exit-multiple) grid — TV usually drives 60–80% of EV, so this table is the real output.

## Interpretation rules (guardrails)

- **Real numbers only.** State currency and units (MMK vs USD matters for a Myanmar conglomerate). Never invent a forecast the user didn't give or that the data can't support.
- **`g < WACC` is non-negotiable** — otherwise the Gordon formula returns negative/infinite TV. Also keep terminal `g` ≤ long-run nominal GDP growth (a firm can't outgrow the economy forever).
- **No circularity.** WACC uses target capital structure, not a value that depends on the DCF output.
- **Unlevered means unlevered** — no interest expense in FCF; leverage lives only in WACC.
- **Cross-check the terminal:** back out the implied exit EBITDA multiple from a Gordon TV (and vice-versa); if they disagree wildly, one assumption is off.
- **Cite sources** for β, ERP, Rf, and cost of debt (flag each as an assumption).

## Output shape

- Hand off to `excel-workbook` — the full model with the FCF build, discounting, terminal, equity bridge, and the WACC×g sensitivity table.
- Hand off to `deck-pro` for the valuation-summary slide (football-field bar), or `pdf-report` for the valuation section of the deal memo.

## Worked example

> **Target:** EBIT 100, tax 25%, D&A 20, CapEx 30, ΔNWC 10 in year 1; FCF grows to 96.0 by year 5. WACC 10%, terminal g 2.5%.
> Year-1 FCF = 100×0.75 + 20 − 30 − 10 = **55.0**. Say the explicit-period PV of FCF₁…₅ sums to **265.0**.
> TV = FCF₅×(1+g)/(WACC−g) = 96.0×1.025/(0.10−0.025) = 98.4/0.075 = **1,312.0**; DF₅ = 1/1.1⁵ = 0.6209 → PV(TV) = **814.6**.
> EV = 265.0 + 814.6 = **1,079.6**. Net debt 200 → Equity = **879.6**. Shares 100 → **8.80/share**.
> Sensitivity: at WACC 9%/g 3.0% price ≈ 11.0; at WACC 11%/g 2.0% ≈ 7.1 — a ±35% swing, so the memo leads with the range, not the point.

## Related

- `comparable-companies` (skill) — market cross-check on the DCF output.
- `scenario-engine` (skill) — wraps this across bull/base/bear cases.
- `methodology-checker` (skill) — audits `g < WACC`, WACC bounds, no circular refs.
