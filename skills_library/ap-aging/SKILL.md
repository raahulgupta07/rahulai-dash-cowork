---
name: ap-aging
when: on_intent
description: Age City Holdings' accounts payable — what we owe suppliers, how overdue, and what falls due next — bucketed by days outstanding per supplier and company. Pick this for "how much do we owe", "what's overdue to suppliers", "AP aging", or "upcoming payment obligations".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about supplier balances owed, overdue payables, AP aging buckets, or
  cash going out to vendors soon. Needs open AP invoices with invoice date, due date, amount, amount
  paid, supplier and company. Produces an aging table (current / 1-30 / 31-60 / 61-90 / 90+) by
  supplier and company, plus a near-term due schedule — the payables side of working capital.
---

# ap-aging

City Holdings runs many companies (City Mart retail, Pahtama, City Express, City F&B) each paying
hundreds of suppliers. AP aging answers two questions the group treasury lives on: how much do we owe
right now, and how overdue is it — because an overdue payable is a supplier-relationship risk and a
late-fee leak, while a not-yet-due one is a cash-timing lever. This is the payables mirror of AR aging.

## The method
1. **Take OPEN items only.** Outstanding = invoice amount − amount paid; drop fully-settled invoices
   (outstanding ≤ 0). Never age a paid invoice.
2. **Age each open item** off the reference date (today or a stated as-of date):
   `days_overdue = as_of_date − due_date`. Not-yet-due (due_date > as_of) = **Current**; else bucket by
   `days_overdue` into **1-30 / 31-60 / 61-90 / 90+**.
3. **Roll up** outstanding MMK by bucket × supplier, and a company-level summary. Show each supplier's
   total and its worst (oldest) bucket.
4. **Upcoming obligations:** for Current items, schedule by due date into next 7 / 30 / 60 days so
   treasury sees the outflow calendar.
5. **DPO context (optional):** total AP / (COGS/365) as a one-line health read — hand to `dpo-analysis`
   for the trend.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; **MMK**, and state the as-of date — aging is meaningless
  without it.
- **Outstanding, not invoiced.** Always net amount paid; a partially-paid invoice ages only its residual.
- A large 90+ balance is a **FINDING to investigate** (disputed invoice, missing GRN, held payment),
  not proof of delinquency — flag it, don't accuse.
- **Credit notes / debit memos** reduce the balance; don't let a negative open item show as a payable.
- Duplicate open invoices (same supplier + invoice no.) silently double the balance — dedupe before
  aging and flag any found (hand to `fraud-detection`).
- Never fabricate a due date; if terms are missing, bucket as "undated" and say so.

## Output shape
- **KPIs:** total AP outstanding, % overdue, oldest bucket balance, count of suppliers with 90+.
- **Aging matrix:** supplier × {Current, 1-30, 31-60, 61-90, 90+, Total} in MMK, sorted by overdue.
- **Due schedule:** outflow due next 7 / 30 / 60 days.
- **Findings:** top overdue suppliers + any duplicate/negative anomalies.
- Hand off to `excel-workbook` (aging schedule) / `dashboard-pro` (treasury view) / `pdf-report`.

## Worked example
> **"What do we owe suppliers as of 30 Jun, and what's overdue?"** Total AP 4,820,000,000 MMK across
> 312 suppliers; 18% overdue. Pahtama Group 640M MMK with 210M in 90+ (a disputed short-delivery on
> invoice PT-2291). Next 30 days 1,240M MMK falls due. **Finding + action:** clear the Pahtama 90+
> dispute with procurement before it damages supply terms; stage the 1.24bn outflow in the cash plan.

## Related
- `dpo-analysis` — turn the AP balance into a days-payable trend.
- `cashflow-forecast` — feed the due schedule into the outflow forecast.
- `vendor-payment-terms` — check the overdue is a real breach, not a terms mismatch.
