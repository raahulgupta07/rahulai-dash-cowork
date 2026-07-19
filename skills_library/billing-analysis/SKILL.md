---
name: billing-analysis
when: on_intent
description: Assess City Holdings' billing quality — accuracy (error/credit-note rate), completeness (unbilled revenue leakage), billing cycle time from delivery to invoice, and disputes — across retail and the wholesale credit book. Pick this when someone asks "are we billing correctly", "what's unbilled", "how long to invoice", or "what's disputed and why".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about billing accuracy / completeness / unbilled or leaked revenue /
  billing cycle time (delivery-to-invoice) / invoice disputes / credit-note rate, for a company, channel
  or the group. Needs the billing ledger with delivery + invoice dates, credit notes/rebills, unbilled
  (delivered-not-invoiced) balances, and dispute records (MMK). Produces accuracy and completeness rates,
  cycle-time stats, and a dispute breakdown.
---

# billing-analysis

Billing is the bridge between revenue earned and cash collected: if City Holdings bills late, bills wrong, or
fails to bill at all, cash is delayed or lost before collections even starts. For a distributor, delivered-but-
unbilled stock is pure revenue leakage, a long delivery-to-invoice gap adds days straight onto DSO, and every
credit note or dispute is rework plus a collectability risk. This skill measures how accurate, complete and fast
the billing process is, and pinpoints where invoices go wrong — the upstream fix that makes AR, DSO and
collections all better.

## The method
1. **Billing accuracy** — `error_rate = credit_notes_and_rebills / invoices_issued` (by count and MMK). Each
   correction is a billing defect; trend it and split by root cause (price, quantity, tax, wrong customer).
2. **Billing completeness** — unbilled revenue = delivered/earned but not invoiced (`unbilled = earned_to_date −
   billed_to_date`, from `revenue-recognition`). Age it: unbilled > terms-length = leakage risk. `completeness =
   billed / (billed + unbilled)`.
3. **Billing cycle time** — `cycle_days = invoice_date − delivery_date` per line; report mean/median and the
   share invoiced within target (e.g. ≤2 days). Every cycle day is a DSO day added downstream.
4. **Disputes** — `dispute_rate = disputed_AR / total_AR` (count and MMK); break down by reason (pricing,
   short-delivery, quality, admin) and average days-to-resolve. Disputed balances are excluded from clean AR/collections.
5. **First-time-right** — `FTR = 1 − error_rate`; the single quality headline. Tie the accuracy, completeness and
   cycle figures back so a "billing problem" is attributed to the right stage (not billed / billed wrong / billed slow).
6. **Reconcile** — billed + unbilled must tie to recognized revenue; credit notes net to the correct period.

## Interpretation rules (guardrails)
- Real numbers only; MMK; state the period and the cycle-time target used.
- **Bill from delivery, not order** — cycle time is measured from control-transfer (delivery/despatch), matching the recognition cut-off.
- **Unbilled is leakage, disputes are quality** — keep them separate; unbilled needs invoicing, disputes need resolving, and both must be excluded from clean overdue AR.
- **A credit-note-then-rebill is one defect, not revenue churn** — don't double-count the reversal as lost revenue.
- Never fabricate an unbilled balance, error, or dispute; if delivery dates are missing, cycle time can't be computed — say so rather than using order date silently.
- **PII care:** customer-level billing errors and disputes are sensitive — mask/aggregate for broad audiences.

## Output shape
- KPI tiles: first-time-right / error rate (%), completeness (%), unbilled MMK, median cycle days, dispute rate (%).
- A cycle-time distribution and an error/dispute breakdown by root cause.
- An unbilled and disputed schedule (customer/line × MMK × age × reason) with the leakage and rework highlighted.
- For a file, hand off to `excel-workbook` (billing scorecard + unbilled/dispute schedules) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"Is our billing clean this month?"** 4,200 invoices issued, 168 credit notes → error rate 4% (FTR 96%), most
> from wholesale price mismatches. Unbilled = 120m MMK of Pahtama deliveries not yet invoiced (completeness 97%),
> some 15+ days old. Median cycle 3 days vs a 2-day target. Dispute rate 2.1% (88m MMK), mostly short-delivery,
> averaging 11 days to resolve. **Decision:** invoice the 120m unbilled now (it's adding ~1.3 days to DSO for
> nothing), fix the wholesale price-list feed causing the credit notes, and put a 5-day SLA on short-delivery
> disputes. Feed unbilled into `revenue-recognition` and the cleaned AR into `ar-aging`/`dso-analysis`.

## Related
- `revenue-recognition` — shares the unbilled/earned-not-billed accrual this quantifies.
- `dso-analysis` — every cycle-time and unbilled day flows straight into DSO.
- `collections-analysis` / `ar-aging` — disputes and clean AR handed off for provisioning and collection.
