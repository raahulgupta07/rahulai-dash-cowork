---
name: vendor-payment-terms
when: on_intent
description: Analyse City Holdings' supplier payment terms — early-pay discounts captured vs missed, actual-vs-agreed payment timing, and terms benchmarking across vendors and companies. Pick this for "are we capturing discounts", "which discounts did we miss", "how do our terms compare", or "should we pay early".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about payment terms, early-payment (prompt-pay) discounts taken or
  forfeited, actual vs contractual payment days, or terms benchmarking. Needs invoices with terms
  (e.g. 2/10 Net 30), invoice date, payment date, amount, discount taken, supplier and company.
  Produces discount capture/leakage, actual-vs-terms timing and a terms benchmark — a direct P&L lever.
---

# vendor-payment-terms

An early-pay discount of 2/10 is a ~36% annualised return on cash — one of the best risk-free yields
City Holdings can earn — yet missed discounts leak silently through AP. Meanwhile some suppliers offer
worse terms than peers for the same category. This skill finds the captured-vs-missed discounts and
benchmarks terms so the group pays optimally and negotiates the laggards.

## The method
1. **Parse terms** into discount %, discount days, and net days (e.g. 2/10 Net 30 → 2%, 10, 30). Flag
   invoices with missing/unparseable terms as "unknown".
2. **Discount capture:** for each discount-eligible invoice, was it paid within discount days?
   - Captured discount = Σ discount taken. Missed = Σ (eligible amount × discount %) where paid after
     the discount window but the discount was available.
3. **Was missing it right?** Value the discount as an annualised rate:
   `rate ≈ (disc% / (100−disc%)) × (365 / (net_days − disc_days))`. If that beats the group's cost of
   cash, missing it was a real loss; if cash was tight, note the trade-off — don't blindly call it waste.
4. **Actual vs terms timing:** `payment_days = payment_date − invoice_date` vs net days — paying early
   (no discount = wasted float), on-terms, or late (goodwill/late-fee risk).
5. **Benchmark terms** by supplier within a category — who gives the worst net days / no discount vs peers.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period.
- A missed discount is only a loss if **its annualised rate beats the cost of cash** AND cash was
  available — present it as a FINDING with that context, not an automatic penalty.
- **Paying early with no discount = leaking float**, the opposite failure to a missed discount; report
  both.
- Don't confuse late payment (past net days) with a missed discount (past discount window) — they're
  different clocks.
- Terms benchmarking must be **within category** — logistics terms ≠ FMCG terms; cross-category ranks
  mislead.
- Never fabricate terms; "unknown" invoices go in their own bucket.

## Output shape
- **KPIs:** discounts captured MMK, discounts missed MMK, capture rate %, avg payment days vs terms,
  early-with-no-discount MMK.
- **Tables:** missed-discount by supplier (with annualised rate); actual-vs-terms timing distribution;
  terms benchmark by category.
- **Findings:** high-value missed discounts worth capturing + suppliers with sub-par terms to renegotiate.
- Hand off to `excel-workbook` / `procurement-savings` / `dpo-analysis`.

## Worked example
> **"Are we capturing supplier discounts?"** Of 3.1bn MMK in 2/10-Net-30 eligible invoices, only 44%
> captured — **~38M MMK of discounts forfeited**, mostly on City F&B ingredient suppliers whose
> invoices sat in approval past day 10. The 2/10 terms annualise to ~37%, far above cost of cash, so
> missing them was a real loss. Separately, 1.2bn MMK was paid at day 8 with no discount available
> (wasted float). **Finding + action:** fast-track discount-eligible invoices through approval; retime
> the no-discount early payments toward terms (→ `dpo-analysis`).

## Related
- `procurement-savings` — captured discounts feed the realised-savings pipeline.
- `dpo-analysis` — the payment-timing lever this optimises.
- `ap-aging` — the open-invoice base these terms apply to.
