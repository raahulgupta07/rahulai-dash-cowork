---
name: content-performance
when: on_intent
description: Content asset performance analysis for City Holdings retail — views, engagement and conversion by content asset (post, email, banner, video, landing page) across the City Mart / City Care / Seasons marketing funnel. Pick it for "content performance", "which content converts", "top posts by conversion", "content ROI by asset".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how individual content assets performed — views, engagement,
  and especially conversion — for City Holdings marketing. Needs asset-level data (asset id,
  type, channel, views/impressions, engagements) joined to conversions/sales attributable to
  each asset. Produces a per-asset funnel readout ranking assets by conversion, not just views.
---

# content-performance

The most-viewed piece of content is rarely the most valuable — reach and engagement are means, conversion is the end. This skill scores each City Holdings content asset down the full funnel (view → engage → click → convert) so the team invests in the recipe cards, product videos and offer emails that actually move baskets, not the ones that merely rack up views.

## The method
1. **Define the asset and the funnel.** One row per asset (post, email, banner, video, landing page). Stages: views/impressions → engagements → clicks → conversions (order or loyalty action). State the conversion event.
2. **Stage conversion rates.** engagement rate = engagements ÷ views; click rate = clicks ÷ engagements (or ÷ views); **conversion rate = conversions ÷ clicks** (and end-to-end view→convert). A weak stage tells you WHERE an asset fails.
3. **Attribute conversions.** Tie conversions to the asset via last-touch, promo code, or landing-page path — name the attribution rule; it's an assumption.
4. **Value per asset.** conversions × avg order margin = incremental margin (MMK); content_ROI = margin ÷ production+distribution cost where cost is known.
5. **Rank and cluster.** Rank by conversion and by margin per view; cluster by content type/theme/format to find repeatable winners, not one-off hits.
6. **Diagnose the drop-off.** High views + low conversion = wrong audience or weak CTA; low views + high conversion = under-distributed winner (scale it).

## Interpretation rules (guardrails)
- **Conversion over views.** Lead the ranking with conversion and margin per view; views alone reward clickbait that doesn't sell.
- **Attribution is a stated assumption.** Per-asset conversion depends on last-touch/promo-code linkage — declare it and treat multi-touch content as contributory.
- **Separate the two failure modes.** Distinguish "seen but doesn't convert" from "converts but barely seen" — they need opposite fixes (creative vs distribution).
- **Real numbers only; MMK; state the period and conversion event.** Don't fabricate conversions for assets with no tracking — mark them unmeasured.
- **Minimum sample.** Need ≥100 views and ≥ a handful of conversions before quoting an asset's conversion rate; thin assets are indicative only.

## Output shape
- **Per-asset funnel table:** asset · type · views · engagement % · click % · **conversion %** · conversions · margin (MMK) · verdict.
- **Top/bottom lists:** best assets by conversion & margin/view; under-distributed winners to scale; high-view/no-convert to fix or drop.
- **Type/theme rollup:** which formats convert repeatably.
- **So-what:** which content recipes to make more of, which to fix, which to distribute wider. Hand off to `social-media-analytics` / `email-campaign` for channel context and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Care content, one month, 40 assets.**
> A "3-step sunscreen routine" reel: 88k views, 4.2% engagement but only 0.3% view→convert. A low-reach "SPF bundle -20%" email: 6k views, 3.1% view→convert, MMK 4.9m margin. Recipe/how-to content averaged 0.4% conversion; direct-offer content 2.6%.
> **Decision:** the high-view reel builds awareness but doesn't sell — keep it top-of-funnel, don't judge it on conversion; the offer email is an under-distributed winner (3% conversion on tiny reach) — scale its distribution across loyalty segments. Rebalance the content calendar toward more direct-offer assets lower in the funnel while keeping how-to content for reach.

## Related
- `social-media-analytics` — upstream engagement/reach for social assets.
- `email-campaign` — email-specific open/click/conversion for email assets.
- `campaign-performance` — the campaign these assets sit inside.
