---
name: shareholder-return
when: on_intent
description: Measure City Holdings group value creation for investor relations / capital markets — TSR, ROE, ROIC vs WACC and EPS growth — the return metrics that show whether the group is creating shareholder value. Real numbers only, MMK, period-stated, value-creation spread shown.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about "shareholder return / TSR / ROE / ROIC / return on capital / EPS
  growth / are we creating value / value creation". Data needed: net income, equity, invested capital,
  NOPAT, WACC, share price/dividends, share count. Output: a value-creation analysis (TSR, ROE, ROIC vs
  WACC, EPS growth) for the board and investors.
---

# shareholder-return

Value is created only when the group earns more on its capital than that capital costs. This skill measures
City Holdings group returns from the owner's seat: total shareholder return, the accounting returns (ROE,
ROIC) and — the decisive test — ROIC versus WACC, plus EPS growth. It matters at group level because the
board allocates capital across operating companies and shareholders judge management on whether that
allocation beats the cost of capital.

## The method

1. **TSR.** total shareholder return = (price change + dividends per share) / opening price, over the period.
   For an unlisted group, use dividend yield + change in equity value / a stated valuation.
2. **ROE.** ROE = net income / average shareholders' equity. Optionally DuPont-decompose = net margin ×
   asset turnover × equity multiplier to show the driver.
3. **ROIC.** ROIC = NOPAT / invested capital, where NOPAT = EBIT × (1 − tax) and invested capital = equity +
   net debt. This is the pre-financing return on all capital deployed.
4. **Value-creation spread.** ROIC − WACC. Positive = value created; multiply by invested capital for the
   economic profit (EVA) in MMK.
5. **EPS growth.** EPS = net income / shares; growth % vs prior year, adjusted for any share issuance/buyback.

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated** — returns tie to the audited profit and balance sheet.
- **ROIC vs WACC is the real test** — a high ROE built on leverage isn't value creation if ROIC < WACC.
- **Use average capital** (opening + closing)/2 for ROE/ROIC, not the closing snapshot.
- **Never fabricate a share price, β or WACC** — flag valuation and cost-of-capital inputs as estimates.
- **Adjust EPS for share-count changes** — growth from a buyback isn't the same as operational growth.

## Output shape

- **Return scorecard** — TSR, ROE, ROIC, EPS growth, each vs prior year and target.
- **ROIC vs WACC spread** — the value-creation gap + economic profit in MMK.
- **DuPont / driver note** — what moved ROE.
- Hand off to `investor-deck`/`deck-pro` (value-creation slide) or `board-pack`/`pdf-report`; model via `excel-workbook`.

## Worked example

> **City Holdings — Value Creation, FY26, MMK:**
> **ROE 15.9%** (net profit 31.4bn / avg equity 197.8bn), up from 15.2%. **NOPAT** = EBIT 45.6bn ×
> (1 − 0.22) = **35.6bn**; invested capital 285.8bn → **ROIC 12.5%**. **WACC 15.3%** → value-creation spread
> **−2.8pts**, i.e. economic profit of **−8.0bn** — the group earns a healthy accounting ROE but is NOT yet
> covering its cost of capital, largely because Retail invested capital returns below WACC. **EPS +2.9%**.
> Message: the deleveraging + Distribution mix-shift narrows the gap; capital discipline in Retail is the
> lever to turn the spread positive. (β/WACC are estimates.)

## Related

- `capital-structure` (skill) — supplies the WACC that ROIC is tested against.
- `dividend-analysis` (skill) — dividends as the cash component of TSR.
- `driver-based-planning` (skill) — models the operating levers that lift ROIC above WACC.
