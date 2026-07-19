---
name: rx-otc-mix
when: on_intent
description: Prescription (Rx) vs OTC vs health-&-beauty sales mix for City Care — revenue and margin split by category, basket composition, and cross-sell attach, so merchandising and category managers see where the money and the margin actually come from.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about the Rx vs OTC vs health-&-beauty split, sales/margin by
  category, which category drives revenue vs profit, basket composition, attach/cross-sell rate,
  or how the mix differs by outlet or over time. Needs line-level sales with a product→category
  map (Rx / OTC / H&B), qty, revenue, and cost (for margin). Produces a mix table, margin-by-category,
  basket/attach metrics, and a merchandising action.
---

# rx-otc-mix

City Care is a health-&-beauty + pharmacy chain, so its P&L is really three businesses under one roof:
low-margin regulated **Rx** dispensing that drives footfall and trust, mid-margin **OTC** self-care, and
high-margin **health & beauty (H&B)**. Revenue mix and margin mix tell opposite stories — Rx can lead
sales while H&B leads profit. This skill splits sales and margin cleanly across the three, reads the
basket to see what sells together, and tells the category manager where to push assortment, promotion
and shelf space.

## The method

1. **Classify every line** — map each SKU to `Rx · OTC · H&B` via the product master category. Unmapped
   SKUs go to an UNMAPPED bucket (a data gap), never silently into a category.
2. **Revenue mix** — `category_revenue / total_revenue`. Report the three shares + MMK by category, by
   outlet, and over the period.
3. **Margin mix** — `gross_margin = revenue − cost`; `margin_% = gross_margin / revenue`. Report MMK
   margin AND margin_% per category. The revenue-share vs margin-share gap is the headline insight.
4. **Basket composition** — per transaction, which categories co-occur. Key metric: **attach rate** =
   share of Rx baskets that ALSO contain an OTC or H&B line (the pharmacy-counter cross-sell). Also
   basket size (lines, MMK) by category-of-anchor.
5. **Mix shift** — compare category shares period-over-period to catch a drift (e.g. H&B share sliding),
   and by outlet to find under-indexing stores.

## Interpretation rules (guardrails)

- **Real numbers only; flag gaps.** UNMAPPED SKUs are reported as a coverage gap with their MMK, never
  folded into a category to make the split look clean. State the period on every figure.
- **Margin needs cost.** If cost/landed-cost is missing for a line, report revenue mix only and mark
  margin as UNAVAILABLE for that slice — do not infer margin from a blanket markup.
- **Rx is footfall, not profit — read it that way.** Don't recommend cutting low-margin Rx; it anchors
  the visit that sells the high-margin H&B. Judge Rx on traffic and attach, not standalone margin.
- **Regulatory note.** Rx lines are dispensing records — never propose promotions/bundling on
  prescription-only medicines; cross-sell recommendations apply to OTC/H&B only.
- **Attach rate needs transaction IDs.** If lines can't be grouped into baskets, report category mix but
  mark basket/attach metrics as INDETERMINATE.

## Output shape

- **KPIs:** revenue share and margin share for Rx / OTC / H&B (side by side) · blended margin_% ·
  Rx→OTC/H&B attach rate.
- **Tables:** category mix (MMK revenue, revenue %, MMK margin, margin %, margin share); mix by outlet;
  top cross-sell category pairs.
- **Charts:** revenue-share vs margin-share (paired bars per category); mix trend over the period (stacked area).
- Hand off to `excel-workbook` (category review pack) or `dashboard-pro` (live category board), or
  `pdf-report` for a monthly category-management readout.

## Worked example

> **City Care — 50 outlets, June 2026:**
> Revenue mix Rx 46% · OTC 31% · H&B 23% (total MMK 4.2B). But margin mix flips: **H&B is 23% of sales
> yet 41% of gross margin** (margin 38%), while Rx is 46% of sales and only 19% of margin (margin 9%).
> Rx→OTC/H&B attach rate = 34% chain-wide but just 19% at the 6 hospital-adjacent outlets — those stores
> dispense heavily but don't convert the visit into self-care/beauty.
> **Action:** protect Rx as the footfall anchor, but lift H&B share at the 6 low-attach outlets — front
> counter cross-merchandising and pharmacist prompts on OTC self-care — since each point of attach shifts
> mix toward the 38%-margin category. (No promotions proposed on any Rx line.)

## Related

- `daypart-sales` (skill) — when in the day each category sells, for staffing the H&B/beauty counter.
- `batch-expiry` (skill) — near-expiry pressure often concentrates in slow OTC/H&B lines.
- `data-quality-audit` (skill) — verify the SKU→category map and cost coverage before trusting the mix.
