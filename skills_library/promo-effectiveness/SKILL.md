---
name: promo-effectiveness
when: on_intent
description: Promo/campaign uplift analysis for retail — measure incremental sales vs a baseline, ROI, cannibalisation and halo effect for City Mart / Ocean promotions. Pick it for "did the promo work", "promo ROI", "incremental sales", "was the discount worth it", "cannibalisation".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks whether a promotion worked, for promo ROI or incremental
  (not just total) sales, or about cannibalisation/halo. Needs SKU-store-day sales spanning
  pre/during/post the promo, the promo calendar (sku, store, dates, discount, mechanic) and
  cost/margin. Produces an incremental-uplift and ROI readout with a repeat/kill call.
---

# promo-effectiveness

A promotion always sells more of the promoted SKU — the real question is how much of that was *incremental* versus sales that would have happened anyway, and what it cost in margin and in cannibalised full-price sales. For a grocer running dozens of concurrent mechanics across four banners, measuring true uplift (not gross lift) is the difference between a profitable calendar and buying your own customers' loyalty at a discount.

## The method
1. **Establish the baseline.** Expected sales without the promo = the promoted SKU's average daily sales in a clean pre-period (typically the 4-6 weeks before, same weekday mix), seasonally adjusted. State the baseline window.
2. **Measure gross lift.** During-promo actual sales for the promoted SKU-stores vs baseline over the same number of days.
3. **Isolate incremental.** incremental units = actual − baseline. If a control group exists (stores/SKUs NOT on promo), use the control's period-over-period change to strip out seasonality/traffic — incremental = actual − (baseline × control_ratio). This is the honest number.
4. **Cannibalisation.** Change in baseline-vs-actual for substitute SKUs in the same category/segment during the promo — sales stolen from full-price siblings. Net incremental = category incremental, not SKU incremental.
5. **Halo.** Change for complementary SKUs / overall basket value of promo-buying baskets vs non-promo baskets (link via `market-basket`).
6. **ROI.** incremental_margin = incremental_units × unit_margin_at_promo_price; promo_cost = discount depth × units sold (funding) + fixed campaign cost. **ROI = incremental_margin ÷ promo_cost**; also report post-period dip (pull-forward payback).

## Interpretation rules (guardrails)
- **Incremental, never gross.** Report uplift net of baseline and, where possible, net of a control group. "Sold 3× more" is meaningless without the counterfactual.
- **Net of cannibalisation.** Always evaluate at the category level too — a promo that lifts one SKU by stealing from three siblings can be net-zero or negative.
- **Watch pull-forward.** A post-promo trough means you shifted demand, not created it. Include the post-period in the ROI window.
- **Real numbers only.** Exclude returns/voids and non-participating stores; align equal trading-day counts across pre/during/post; state the promo mechanic (price cut / multibuy / bundle) — they behave differently.
- **Minimum sample.** Need >=30 promo-store-days (or a real control) before quoting an ROI; flag thin promos as indicative only.

## Output shape
- **Uplift KPIs:** baseline units, actual units, incremental units & %, cannibalisation units, net incremental, halo value.
- **ROI line:** incremental margin (MMK) · promo cost (MMK) · ROI × · post-period dip.
- **Per-promo table** when several ran: promo · SKU · mechanic · incremental % · net incremental · ROI · verdict.
- **So-what:** repeat / adjust / kill per promo. Hand off to `dashboard-pro` for an interactive promo scorecard, or `excel-workbook` / `pdf-report` for the trade-plan review.

## Worked example
> **City Mart, "Cooking oil 1L −15%" multibuy, 60 stores, 2 weeks.**
> Baseline 4,200 units/wk → actual 11,900/wk = gross lift 183%. Control (non-promo stores) rose 6% on seasonality, so **incremental ≈ 7,200 units/wk**. But 2L oil (full price) fell 1,900 units — cannibalisation — so **net incremental ≈ 5,300**. Incremental margin MMK 21.2m vs promo funding MMK 18.6m → **ROI 1.14×**, with a mild post-period dip (−8% week 3).
> **Decision:** marginally profitable but cannibalising the higher-margin 2L pack — repeat only as a traffic driver during a footfall-soft window, and cap it so it doesn't run back-to-back (the week-3 dip is pull-forward, not new demand).

## Related
- `market-basket` — quantify the halo (what else promo baskets contain).
- `markdown-optimization` — clearance discounting is a different objective (clear stock, not drive traffic).
- `sku-velocity-abc` — check the promoted SKU's underlying velocity/class first.
