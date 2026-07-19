---
name: three-way-match
when: on_intent
description: Run City Holdings' three-way match — purchase order vs goods receipt vs supplier invoice — to catch over-billing, under-delivery, price and quantity mismatches before payment. Pick this for "does the invoice match the PO and receipt", "three-way match exceptions", "are we being over-billed", or "invoices without a receipt".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks whether invoices reconcile to POs and goods receipts, about billing
  exceptions, price/quantity variances, or invoices paid without proof of receipt. Needs PO lines
  (qty, unit price), goods-receipt lines (qty received), and invoice lines (qty billed, price billed),
  keyed to match. Produces matched vs exception lines with the MMK at risk — a pre-payment control.
---

# three-way-match

Paying an invoice that doesn't match what was ordered and received is how City Holdings over-pays and
how fraud slips through. The three-way match — PO (what we agreed) vs GRN (what arrived) vs invoice
(what we're billed) — is the core AP control. Every unmatched line is money potentially over-billed or
goods never received, caught *before* the payment leaves.

## The method
1. **Align the three docs** per line via PO number + line/item. A clean match needs all three present.
2. **Quantity match:** billed qty ≤ received qty ≤ ordered qty (within tolerance). Billed > received =
   **over-billing**; received < ordered = under-delivery; invoice with **no GRN** = paying for goods not
   proven received (highest risk).
3. **Price match:** invoice unit price = PO unit price within tolerance (default ±2% or a fixed MMK
   threshold). Higher = **over-charge**.
4. **Amount at risk** per exception = (billed − allowed) × price, or the full line if no receipt exists.
5. **Classify** each line: matched / price exception / qty exception / no-GRN / no-PO (off-contract) /
   duplicate-invoice, and total MMK by class.
6. **Tolerances:** apply a small tolerance band so rounding/freight don't flood exceptions; state the
   band used.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period and the tolerance band applied.
- Exceptions are **FINDINGS to resolve, not accusations** — a mismatch is often a partial delivery,
  a freight line, or a timing gap, not fraud. Flag; let AP/procurement adjudicate.
- **No-PO and no-GRN invoices are the top-risk buckets** — a missing document is worse than a small
  variance; surface them first.
- Don't net a shortfall against an over-bill across lines — each exception stands alone.
- Duplicate invoices (same supplier + invoice no. + amount) short-circuit the match entirely → hand to
  `fraud-detection`.
- Never invent a receipt or PO to force a match; unmatched stays unmatched.

## Output shape
- **KPIs:** lines matched %, exception count, MMK at risk, no-GRN MMK, no-PO MMK.
- **Exception register:** line-level table with class, PO/GRN/invoice values, variance MMK, supplier.
- **Findings:** the largest over-bills, no-receipt payments, and off-contract invoices to hold/recover.
- Hand off to `pdf-report` (audit memo) / `excel-workbook` (exception register) / `fraud-detection`.

## Worked example
> **"Check this month's invoices against POs and receipts."** Of 1,940 invoice lines, 96% matched
> within ±2%. Exceptions: **214M MMK** at risk — a City Express fuel supplier billed 3% above PO price
> on 62 lines (58M MMK over-charge), and **11 invoices totalling 96M MMK had no goods receipt**.
> **Finding + action:** hold the 11 no-GRN invoices pending receipt confirmation; raise the fuel price
> variance with procurement and recover the 58M over-charge before the next payment run.

## Related
- `fraud-detection` — duplicate invoices and no-PO patterns this surfaces.
- `internal-controls-review` — three-way match is a key control this tests.
- `ap-aging` — the open invoices these exceptions should be held out of.
