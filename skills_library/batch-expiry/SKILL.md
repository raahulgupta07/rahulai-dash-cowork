---
name: batch-expiry
when: on_intent
description: Batch/expiry and shelf-life risk analysis — what expires in N days, value-at-risk, write-off exposure, and FEFO compliance for City Care pharmacy (drugs + health & beauty) and Seasons bakery perishables.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks what expires in the next N days, value at risk from near-expiry
  stock, write-off exposure, slow-movers that will expire before they sell, or whether outlets
  are picking oldest-batch-first (FEFO). Needs batch-level stock with expiry_date + cost/retail
  value + on-hand qty; optionally sales velocity. Produces expiry buckets, MMK value-at-risk, a
  per-outlet FEFO-breach list, and a pull/markdown action list.
---

# batch-expiry

Near-expiry stock is a dual liability: for City Care pharmacy, dispensing an expired drug is a
patient-safety and regulatory breach (FDA Myanmar / store licence); for Seasons perishables, a day
past shelf-life is pure write-off. This skill turns raw batch stock into a ranked, costed picture of
what is about to expire, where it sits, and what it is worth — so a manager pulls or discounts stock
BEFORE it becomes a loss or a hazard, not after.

## The method

1. **Days-to-expiry per batch** — `days_to_expiry = expiry_date − as_of_date` for every batch with
   on-hand qty > 0. Never infer expiry from received-date; if `expiry_date` is null, flag the batch
   as UNKNOWN-EXPIRY (a data gap, not a safe assumption).
2. **Bucket the risk** — group into `EXPIRED (<0d) · ≤7d · ≤30d · ≤90d · >90d`. Pharmacy uses tighter
   buckets (many SKUs need 3–6 months dispensing life); bakery collapses to `today · ≤3d · >3d`.
3. **Value at risk** — per batch `qty × unit_cost` (write-off exposure) AND `qty × retail` (lost
   sales). Roll up by bucket, by outlet, by category. Report in MMK.
4. **FEFO compliance** — First-Expiry-First-Out. For each SKU×outlet, if a NEWER-expiry batch sold
   while an OLDER-expiry batch of the same SKU still had stock, that is a FEFO breach → the old batch
   is now stranded near expiry. Count breaches and the MMK they stranded.
5. **Will-it-sell gate** — for near-expiry batches, compare on-hand qty to recent daily sales velocity:
   `days_of_cover = qty / avg_daily_units`. If `days_of_cover > days_to_expiry`, the batch cannot
   clear in time → it WILL expire unless pulled/discounted/transferred.

## Interpretation rules (guardrails)

- **Expiry is safety-critical — never guess.** A null/blank/malformed `expiry_date` is reported as a
  data gap, never bucketed as "far off". State the as-of date on every number.
- **Regulatory note (pharmacy).** Any EXPIRED batch with qty > 0 is a compliance finding, not a
  markdown candidate — it must be quarantined/destroyed per FDA Myanmar rules, never sold or returned
  to shelf. Surface these first and separately.
- **Cost vs retail are different questions.** Write-off exposure uses COST; lost-sales uses RETAIL.
  Label which one every MMK figure is.
- **Velocity needs a real sample.** Don't call a batch "will expire" off < 2 weeks of sales history;
  mark thin-history SKUs as INDETERMINATE.
- **FEFO breach ≠ theft.** It usually means shelf rotation, not fraud — frame it as a process fix.

## Output shape

- **KPIs:** total value-at-risk (MMK, cost) · #EXPIRED batches with qty>0 (pharmacy: flagged) · #outlets
  with FEFO breaches.
- **Tables:** expiry-bucket table (batches / units / MMK cost / MMK retail per bucket); top-20 at-risk
  batches (SKU, outlet, expiry, qty, days_of_cover, MMK); per-outlet FEFO-breach list.
- **Charts:** value-at-risk by bucket (bar), by outlet (bar).
- Hand off a compliance/action pack to `pdf-report` or `docx-report` (regulatory-style, for pharmacy
  QA), or `excel-workbook` for the pull list, or `dashboard-pro` for a live expiry monitor.

## Worked example

> **City Care — as-of 2026-07-12, near-expiry sweep across 50 outlets:**
> ≤30-day bucket = 214 batches, MMK 18.6M at cost. Of those, **7 batches (MMK 0.9M) are ALREADY
> EXPIRED with stock on shelf** at 4 outlets — flagged as regulatory findings, quarantine now.
> A slow-mover (imported multivitamin, MMK 2.1M cost, 30 units at Junction outlet) has 41 days of
> cover but only 18 days to expiry → cannot clear. FEFO check found Yankin outlet sold a Sep-expiry
> batch while a Jul-expiry batch of the same SKU sat behind it (stranded MMK 220k).
> **Action:** quarantine the 7 expired batches (compliance), transfer the Junction multivitamin to a
> higher-velocity outlet or discount 30%, and re-brief Yankin on front-of-shelf oldest-first rotation.

## Related

- `cold-chain` (skill) — temperature excursions that shorten effective shelf-life before the printed date.
- `wastage-analysis` (skill) — what actually got written off after expiry, to close the loop.
- `data-quality-audit` (skill) — audit the batch table's expiry_date completeness before trusting these numbers.
