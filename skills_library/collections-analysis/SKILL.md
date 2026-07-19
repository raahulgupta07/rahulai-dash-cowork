---
name: collections-analysis
when: on_intent
description: Assess City Holdings' collections performance across the wholesale credit book — collection effectiveness (CEI), promise-to-pay kept vs broken, at-risk receivables, and cash application quality. Pick this when someone asks "how well are we collecting", "which promises broke", "what's at risk of not collecting", or "how clean is our cash application".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about collections performance / collection effectiveness (CEI) /
  promise-to-pay / at-risk or uncollectable receivables / cash application / unapplied cash, for a
  collector, customer, segment or the group. Needs open AR with due dates, payments received with dates,
  promise-to-pay records, and any unapplied/on-account cash (MMK). Produces CEI, PTP kept-rate, an at-risk
  list, and a cash-application quality read.
---

# collections-analysis

Aging tells you what's overdue; collections analysis tells you how well City Holdings is actually getting the
cash IN. For a distributor living on trade credit, the difference between a 90+ balance that collects and one
that becomes a write-off is the collections process: did the customer promise to pay, did they keep it, and is
the cash being applied cleanly to the right invoices? This skill measures collection effectiveness, tracks
promises, flags what's at risk of never collecting, and checks that received cash is properly matched — so the
provision in `ar-aging` is grounded in real collectability, not hope.

## The method
1. **Collection Effectiveness Index (CEI)** —
   `CEI = (opening_AR + credit_sales − closing_AR) / (opening_AR + credit_sales − closing_current_AR) × 100`.
   Cash collected as a % of what WAS collectable in the period; 100% = collected everything due. Trend it.
2. **Promise-to-pay (PTP)** — `kept_rate = promises_paid_on_time / promises_made`; a low kept-rate means the
   customer's commitments are unreliable — a stronger churn/write-off signal than age alone. Track broken PTP MMK.
3. **At-risk receivables** — flag balances by risk drivers: 90+ days AND (broken PTP OR no contact OR disputed OR
   customer on `credit-risk-scoring` watchlist). `at_risk = Σ balances meeting the rule`; this is the write-off pipeline.
4. **Cash application quality** — `unapplied % = on_account_cash / total_cash_received`; high unapplied cash means
   payments aren't matched to invoices → aging looks worse than reality and collectors chase paid invoices. Age the unapplied.
5. **Collector / segment view** — CEI, PTP kept-rate and at-risk MMK by collector and segment to locate the
   process gap (people vs customers).
6. **Reconcile** — collected cash + write-offs + still-open must tie to the AR movement; unapplied cash bridges
   the gap between "received" and "applied".

## Interpretation rules (guardrails)
- Real numbers only; MMK; state the period and whether the base is recognized revenue / credit sales.
- **CEI measures process, DSO measures outcome** — report both; a good CEI with rising DSO means terms loosened, not collectors failing.
- **Broken PTP is a leading write-off signal** — weight it above raw age when building the at-risk list.
- **Unapplied cash inflates aging** — always net it before calling a balance overdue; a "90+" that's really paid-but-unmatched is a cash-app defect, not a credit loss.
- Never fabricate a payment, a promise, or an at-risk balance; if PTP data is absent, base at-risk on age + dispute + watchlist only and say so.
- **PII care:** collector and customer names are sensitive — mask/aggregate for broad audiences.

## Output shape
- KPI tiles: CEI (%), PTP kept-rate (%), at-risk MMK, unapplied cash (MMK and % of receipts).
- A CEI/PTP trend by period and a breakdown by collector/segment.
- An at-risk receivables list (customer × balance × age × risk driver) feeding the provision and watchlist.
- For a file, hand off to `excel-workbook` (collections scorecard + at-risk schedule) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"How are collections doing this month?"** CEI 82% (down from 90%), PTP kept-rate 61% — of 340m MMK promised,
> 133m broke. At-risk = 210m MMK (90+ with broken PTP or dispute), led by Ayeyar Trading (85m, two broken
> promises). Unapplied cash = 95m MMK (7% of receipts), some of it against invoices collectors are still chasing.
> **Decision:** clear the 95m unapplied first (it will drop aging for free), escalate Ayeyar to hold-shipment and
> a specific provision, and coach the collector whose PTP kept-rate is 40%. Feed the at-risk list to `ar-aging`
> for provisioning and `credit-risk-scoring` for the watchlist.

## Related
- `ar-aging` — supplies the overdue balances; consumes this at-risk list for provisioning.
- `dso-analysis` — the outcome metric this process view explains.
- `credit-risk-scoring` — at-risk and broken-PTP customers feed the watchlist and limit review.
