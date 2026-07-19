---
name: customer-lifetime-value
when: on_intent
description: Customer Lifetime Value (LTV) and LTV:CAC analysis for City Holdings retail — expected gross margin a customer delivers over their relationship, and whether it justifies acquisition cost. Pick it for "LTV", "customer lifetime value", "LTV to CAC ratio", "is this customer segment worth acquiring", "payback".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks for LTV, customer lifetime value, LTV:CAC, or acquisition
  payback for City Rewards members or a City Holdings segment. Needs per-customer purchase
  history (margin, frequency, tenure) or segment averages, a retention/churn estimate, and CAC
  (from `customer-acquisition-cost`). Produces an LTV and LTV:CAC readout with a segment-invest call.
---

# customer-lifetime-value

A customer is worth the stream of gross margin they'll deliver before they lapse — not their next basket. LTV turns loyalty data into a number City Holdings can spend against: it tells you how much a City Rewards member is worth over their life, which segments deserve acquisition and retention investment, and — paired with CAC — whether the whole growth engine actually pays back.

## The method
1. **Work in margin, per period.** avg_margin_per_period = avg order value × gross_margin_% × purchase frequency per period (e.g. per year). Use margin, not revenue.
2. **Estimate lifespan / retention.** Either avg customer lifespan (years) from tenure data, or lifespan ≈ 1 ÷ churn_rate when churn is stable. State which and the retention rate used.
3. **Simple LTV.** **LTV = avg_margin_per_period × lifespan** (or avg_margin_per_period × retention ÷ (1 − retention) for a geometric-retention form). Discount future margin (÷(1+r)^t) only when horizons are long — state if you did.
4. **Segment it.** Compute LTV per segment (RFM tier, banner, city, acquisition channel) — a blended LTV hides the high-value core and the churny tail.
5. **LTV:CAC.** **LTV ÷ CAC** for the same segment/channel. >3 = healthy and scalable; ~1 = you're buying customers at cost; <1 = losing money on acquisition.
6. **Payback.** months of margin to recover CAC = CAC ÷ avg_margin_per_month — how long capital is tied up before a customer is profitable.

## Interpretation rules (guardrails)
- **Margin, not revenue.** Revenue-based "LTV" overstates worth by the whole cost base; always use gross margin.
- **Retention is the biggest lever and the biggest assumption.** State the churn/retention rate; small changes swing LTV hugely — show the assumption, don't bury it.
- **Segment or it misleads.** One org-wide LTV averages a loyal core with one-and-done buyers; report by segment/channel and pair with its CAC.
- **Real numbers only; MMK; state the period, horizon and discount.** Don't fabricate lifespan — flag when tenure history is too short to observe it.
- **Minimum sample.** Need enough tenure history (or a defensible churn rate) and ≥50 customers per segment; younger cohorts give a lower-bound LTV only.

## Output shape
- **LTV KPIs (blended + per segment):** avg margin/period · frequency · retention/lifespan · **LTV (MMK)**.
- **LTV:CAC table:** segment/channel · LTV · CAC · **LTV:CAC** · payback months · verdict.
- **So-what:** where to invest acquisition and retention; which segments are unprofitable to buy. Hand off to `customer-acquisition-cost` for the CAC side, `rfm-segmentation` for the tiers, and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Rewards, two segments, annual basis.**
> "Family regulars": order MMK 42,000 × 22% margin × 34 trips/yr = MMK ~314k margin/yr, retention 82% → lifespan ~5.6yr → **LTV ≈ MMK 1.76m**; CAC MMK 1,700 → **LTV:CAC ~1,030** (huge). "Deal-seekers": MMK 28,000 × 12% margin × 9 trips = MMK ~30k/yr, retention 41% → lifespan ~1.7yr → **LTV ≈ MMK 51k**; CAC MMK 8,400 → **LTV:CAC ~6**.
> **Decision:** family regulars are extraordinarily valuable — protect retention (any churn there is expensive) and acquire more of that profile even at higher CAC; deal-seekers still clear >3 but barely justify high-CAC channels, so acquire them only through cheap channels and avoid deepening the discounts that define them.

## Related
- `customer-acquisition-cost` — the CAC that LTV is measured against.
- `rfm-segmentation` — the segments to compute LTV within.
- `cohort-retention` — the retention curve that drives lifespan.
