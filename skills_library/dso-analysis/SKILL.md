---
name: dso-analysis
when: on_intent
description: Measure City Holdings' days sales outstanding — the DSO trend over time, by customer and segment, and versus target — to show how long cash is tied up in the wholesale credit book. Pick this when someone asks "how fast are we collecting", "what's our DSO", "is collection getting slower", or "DSO by customer/segment vs target".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about DSO / days sales outstanding / collection period / are we collecting
  slower / DSO by customer or segment / DSO vs target, for a company, segment or the group. Needs accounts
  receivable balances and the period's recognized revenue, ideally by customer/segment and over several
  periods, plus the DSO target (MMK). Produces the DSO trend, breakdowns, and the gap to target in days and cash.
---

# dso-analysis

DSO is how many days of sales are sitting unpaid in receivables — the headline speed-of-collection metric for a
credit-extending distributor like City Holdings. A rising DSO quietly consumes cash: every extra day of DSO is
real MMK frozen in the wholesale book instead of funding stock or paying suppliers. This skill trends DSO, breaks
it down to find WHERE cash is trapped (which customers, which segment), and measures the gap to target so the
finance team can size the collections opportunity in cash, not just days.

## The method
1. **DSO** — `Accounts Receivable / Recognized Revenue × days-in-period`. Use recognized (earned) revenue, not
   billed, and state the day count (30/90/365). Use **average AR** ((opening+closing)/2) when balances swing.
2. **Trend** — plot DSO across periods; a persistent rise = collections slipping or terms loosening, independent
   of sales volume (the ratio normalises for size).
3. **By customer / segment** — compute DSO per customer or segment (`their AR / their revenue × days`) to locate
   the drag; a group DSO of 45 can hide one segment at 90.
4. **Best-possible DSO** — `current_AR / revenue × days` (current bucket only) = the DSO if nothing were overdue;
   the gap to actual DSO is the overdue drag.
5. **Vs target** — `gap_days = DSO − target_DSO`; convert to cash: `cash_gap = gap_days × (revenue / days)`.
   That MMK figure is the collections prize and the number to put in front of management.
6. **Cross-check with aging** — a DSO rise should reconcile with a heavier 90+ bucket in `ar-aging`; if they
   disagree, one of the inputs (revenue base or AR snapshot) is off.

## Interpretation rules (guardrails)
- Real numbers only; MMK; state the period, day-count convention, and whether AR is average or a snapshot.
- **DSO uses revenue, not COGS** — mixing bases (as in DPO/DIO) makes it meaningless.
- **Use recognized revenue** — billing DSO on invoiced-but-unearned or on collected cash distorts the ratio.
- **A single-month snapshot is noisy** — a month-end spike inflates DSO; prefer average AR or a rolling revenue base.
- Never fabricate a target; if none is set, state the assumed benchmark (e.g. terms + a tolerance) and mark it indicative.
- **PII care** on customer-level DSO — mask or aggregate for broad audiences; don't expose one customer's terms to others.

## Output shape
- A DSO trend line (period × DSO) with the target line and best-possible-DSO overlaid.
- A DSO-by-customer/segment table, ranked, with each one's gap to target in days and MMK.
- KPI tiles: group DSO, target, gap (days), and the cash a 1-day DSO cut is worth (revenue/days).
- For a file, hand off to `excel-workbook` (DSO model + breakdowns) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"Is our collection slowing, and by how much cash?"** Group DSO rose 41→52 days over the quarter on flat
> revenue of 9,000m MMK/90 days = 100m/day. Gap to the 45-day target = 7 days ≈ **700m MMK** trapped. The drag
> is entirely the wholesale segment (DSO 78, best-possible 40 → overdue drag of 38 days); retail is 6 days.
> **Decision:** the cash is stuck in wholesale collections, not retail — set a collections push on the 90+ names
> from `ar-aging`; recovering 3 of the 7 gap-days frees ~300m MMK. Hold limit increases until DSO falls.

## Related
- `ar-aging` — the bucket detail behind the overdue drag in DSO.
- `collections-analysis` — the action plan to close the DSO-to-target gap.
- `working-capital` — folds DSO into the cash-conversion cycle alongside DIO/DPO.
