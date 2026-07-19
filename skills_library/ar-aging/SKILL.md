---
name: ar-aging
when: on_intent
description: Age City Holdings' accounts receivable into buckets (current / 1–30 / 31–60 / 61–90 / 90+ days past due), rank overdue by customer, and size the expected-credit-loss provision across the wholesale credit book. Pick this when someone asks "who owes us and how late", "what's our overdue AR", "aging by customer", or "how much should we provision".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about AR aging / overdue receivables / past-due buckets / who owes us /
  bad-debt or ECL provision, for a customer, segment, company or the group. Needs open receivables with
  invoice date, due date (or payment terms) and balance, plus credit notes and dispute flags (MMK).
  Produces aging buckets that reconcile to total AR, an overdue-by-customer ranking, and a provision estimate.
---

# ar-aging

Accounts-receivable aging tells City Holdings how much of the money owed by its wholesale credit customers is
current versus dangerously late. For a distributor extending trade credit, the 90+ bucket is the sharp end of
cash and credit risk: the older a balance, the less likely it collects, so aging directly drives the bad-debt
provision and the decision to hold shipments or tighten limits. This skill buckets every open invoice by days
past due, ranks the worst customers, and turns the aging profile into a provision the finance team can book.

## The method
1. **Compute days past due** — `dpd = as_of_date − due_date` per open invoice (due date = invoice date +
   payment terms if no explicit due date). Not-yet-due = Current.
2. **Bucket** — Current (dpd ≤ 0) / 1–30 / 31–60 / 61–90 / 90+ days past due. Bucket totals MUST sum to total
   open AR. Age at the invoice grain, then roll up to customer.
3. **Overdue by customer** — `overdue = AR − current`; rank customers by overdue MMK and by `overdue % of their balance`.
4. **Overdue ratio** — group `overdue % = overdue / total_AR`; track the 90+ share as the headline risk metric.
5. **Provision (expected credit loss)** — apply a loss rate per bucket to its balance:
   `provision = Σ bucket_balance × loss_rate_bucket` (e.g. Current 0.5% / 1–30 2% / 31–60 5% / 61–90 15% / 90+ 40%,
   or the org's own historical roll-rates). Add 100% specific provision for disputed/insolvent accounts.
6. **Exclude correctly** — net settled credit notes against the right invoice; separate genuinely disputed
   balances (not a collections problem) so they don't distort the provision or the collector's worklist.

## Interpretation rules (guardrails)
- Real numbers only; MMK; state the as-of date and the payment-terms assumption used for due dates.
- **Buckets must reconcile to total AR** — a residual means missing/mis-dated invoices; show it, don't drop it.
- **Age by due date, not invoice date** — a 60-day-terms invoice at 45 days old is CURRENT, not overdue.
- **Disputed ≠ overdue** — flag disputes separately; they need resolution, not a dunning letter, and are 100%-provided if lost.
- Never fabricate a balance or a loss rate; if the loss curve is unknown, state the assumed rates and mark the provision as indicative.
- **PII care:** customer names/IDs are confidential — aggregate or mask when the audience is broad; never expose one customer's balance to another.

## Output shape
- An aging table: bucket × MMK × % of AR, with the 90+ share highlighted, reconciled to total AR.
- Overdue-by-customer ranking (top N) with each customer's bucket split and overdue %.
- A provision schedule: bucket × balance × loss rate × provision, plus specific-provision line for disputes.
- For a file, hand off to `excel-workbook` (aging schedule + provision model) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"Show our AR aging and what to provision."** Total AR 4,200m MMK: Current 2,600 / 1–30 700 / 31–60 400 /
> 61–90 250 / 90+ 250. 90+ share = 6%, but 180m of the 90+ is a single customer, Shwe Pyi Distribution, at
> 140 days. Provision at standard rates ≈ 0.5%·2600 + 2%·700 + 5%·400 + 15%·250 + 40%·250 = **~192m MMK**, plus
> Shwe Pyi flagged for a 100% specific review. **Decision:** hold further shipments to Shwe Pyi and route it to
> `collections-analysis`; the overall book is healthy (94% within 90 days). Feed the 90+ list into `dso-analysis`.

## Related
- `dso-analysis` — converts this AR into days and trends it vs target.
- `collections-analysis` — works the overdue-by-customer list this produces.
- `credit-risk-scoring` — the 90+/disputed customers feed the watchlist and limit review.
