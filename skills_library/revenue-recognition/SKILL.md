---
name: revenue-recognition
when: on_intent
description: Recognize City Holdings' revenue correctly under an IFRS 15 lens — split point-in-time (retail/distribution sell-through) from over-time, and separate billed, unbilled (accrued) and deferred (unearned) revenue across the wholesale credit book. Pick this when someone asks "how much revenue did we actually earn", "what's deferred/unbilled", or "is this revenue recognized yet".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about revenue recognition / earned vs billed / deferred (unearned) /
  unbilled (accrued) revenue / point-in-time vs over-time / cut-off, for a company, channel or the group.
  Needs the sales/billing ledger with invoice + delivery/service dates, contract terms (advance vs
  arrears), and any deferral/accrual entries (MMK). Produces recognized revenue by pattern with the
  deferred and unbilled reconciliation.
---

# revenue-recognition

Recognized revenue is the revenue City Holdings has actually EARNED in a period — not what it invoiced and
not what it collected. For a retail/distribution group most sales are earned point-in-time (control of goods
passes to a City Mart shopper or a Pahtama wholesale customer on delivery), but service and subscription-style
lines earn over-time, and any cash taken before delivery is a liability, not revenue. Getting this line right
is the foundation of every downstream margin, AR and DSO number; overstating it inflates receivables and hides
credit risk.

## The method
1. **Classify each revenue stream** — point-in-time (goods delivered/collected: retail POS, wholesale despatch)
   vs over-time (services, listing/rental fees, maintenance recognized `earned = contract_value × elapsed/total`).
2. **Point-in-time cut-off** — revenue is earned when control transfers (delivery/despatch date), NOT invoice
   date. Recognized = sum of lines whose delivery date ∈ period. A goods-in-transit sale invoiced this month
   but delivered next month is NOT this month's revenue.
3. **Deferred (unearned) revenue** — cash received or invoiced in advance of delivery/service = a liability.
   `deferred = advance_billings − earned_to_date`. Release to revenue as it is earned.
4. **Unbilled (accrued) revenue** — earned but not yet invoiced (goods delivered, invoice pending) = an asset,
   the front end of the AR pipeline. `unbilled = earned_to_date − billed_to_date` (when positive).
5. **Reconcile** — `recognized_revenue = billed_revenue − deferred_release_out + unbilled_accrued`, and it must
   tie to the movement in deferred + unbilled balances. Exclude credit notes and cancelled orders.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; state currency = MMK and the exact period + cut-off date.
- **Earned ≠ billed ≠ collected** — never call an invoice "revenue" if goods haven't transferred; never call
  cash "revenue" if it's an advance (that's deferred).
- **Exclude credit notes, returns and disputed lines** from recognized revenue; net them in the right period.
- Deferred is a LIABILITY and unbilled is an ASSET — never net them into one number without showing both.
- Never fabricate a deferral or accrual balance; if delivery dates are missing, say so and fall back to
  invoice-date with a stated caveat, don't guess the cut-off.
- Recognized revenue must reconcile to the billed total via the deferred/unbilled bridge — show the tie-out.

## Output shape
- A recognition table: stream × (billed, deferred movement, unbilled movement, recognized) with a group row.
- KPI tiles: recognized revenue (MMK), deferred balance, unbilled balance, % over-time vs point-in-time.
- A cut-off note listing any invoices reclassified across the period boundary.
- For a file, hand off to `excel-workbook` (recognition schedule + deferral waterfall) or `pdf-report`.

## Worked example
> **"How much of April's MMK 2.1bn billed did we actually earn?"** Pahtama distribution billed 2,100m but
> 180m was advance-billed stock not yet despatched (deferred) and 95m of goods delivered late-March was billed
> in April (belongs to March). Meanwhile 120m of April deliveries are still unbilled (accrued). Recognized April
> revenue = 2,100 − 180 − 95 + 120 = **1,945m MMK**. **Decision:** the 180m deferred sits as a liability until
> despatch and the 120m unbilled should be invoiced now to start the AR/DSO clock — flag it to billing. Feed the
> recognized figure (not the billed one) into `revenue-bridge` and margin analysis.

## Related
- `revenue-bridge` — decomposes the recognized-revenue change period-over-period.
- `billing-analysis` — quantifies the unbilled backlog and billing cycle time behind the accrual.
- `working-capital` / `ar-aging` — consume recognized revenue as the DSO and receivables base.
