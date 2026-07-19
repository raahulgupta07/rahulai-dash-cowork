---
name: dpo-analysis
when: on_intent
description: Track City Holdings' Days Payable Outstanding — how long the group takes to pay suppliers — vs contractual terms, over time and by company, as a working-capital lever. Pick this for "how fast do we pay", "DPO trend", "are we paying too early", or "how much cash could we free by paying to terms".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about payment speed to suppliers, DPO trend, paying early vs late vs
  terms, or the cash impact of stretching/tightening payment timing. Needs AP balance (or payments),
  COGS/purchases for the period, and contractual payment terms. Produces DPO by period and company vs
  a terms benchmark, with the MMK working-capital effect of each day of DPO.
---

# dpo-analysis

Every extra day City Holdings holds cash before paying suppliers is interest-free working capital — but
paying *later than agreed* burns supplier goodwill and can forfeit early-pay discounts. DPO measures the
balance. Because the group buys billions in COGS a year, one day of DPO is hundreds of millions of MMK,
so this is a genuine treasury lever, not an accounting curiosity.

## The method
1. **Compute DPO** for each period: `DPO = (Average AP / COGS) × days_in_period`, where average AP =
   (opening + closing)/2. Use purchases instead of COGS if inventory swings distort it — state which.
2. **Trend it** month/quarter over ≥4 periods per company and for the group, so a drift is visible.
3. **Benchmark vs terms.** Convert weighted-average contractual terms (e.g. Net 45) to a target-DPO
   band; DPO below terms = paying early (cash left on the table), well above = stretching (risk).
4. **Size the lever:** value of one DPO day = `COGS / days_in_period`; gap to terms × that = MMK cash
   freed or at risk.
5. **Segment** by company and top suppliers — a group DPO of 42 can hide City Express at 20 and City
   Mart at 55; the average lies.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period, days basis (365/actual), and whether COGS or purchases.
- **Average AP, not closing** — a spot balance on a payment-run day misreads the trend.
- DPO must be read **against terms**, not maximised blindly — beyond terms is a supplier-risk FINDING,
  not a win.
- A DPO *jump* can be a genuine slowdown OR just late invoice booking / a period-end push — investigate
  before declaring a trend.
- Don't average DPO across companies with very different COGS; weight by COGS or report separately.
- Exclude intercompany payables or they inflate the group number; note the exclusion.

## Output shape
- **KPIs:** current DPO, prior-period DPO, terms benchmark, MMK value of one DPO day, gap-to-terms MMK.
- **Trend chart:** DPO by period, group and per company, with the terms band overlaid.
- **Findings:** who's paying early (discount/cash opportunity) vs stretched past terms (risk).
- Hand off to `excel-workbook` (DPO model) / `dashboard-pro` (treasury KPI) / `working-capital`.

## Worked example
> **"What's our DPO trend and is there cash to free?"** Group DPO rose 38→41 days over 4 quarters
> (COGS 92bn MMK/yr → one day ≈ 252M MMK). But City Mart pays at 33 days on Net-45 terms — 12 days
> early ≈ **3.0bn MMK** of working capital sitting idle. City Express sits at 58 vs Net-45 (stretched).
> **Finding + action:** move City Mart toward terms to free ~3bn; review City Express's 58-day stretch
> for supplier-risk and lost goodwill before it hits pricing.

## Related
- `ap-aging` — the balance and overdue detail behind the DPO number.
- `working-capital` — DPO alongside DSO and DIO in the cash-conversion cycle.
- `vendor-payment-terms` — whether early payment is capturing a discount or just leaking cash.
