---
name: competitor-analysis
when: on_intent
description: Competitor benchmarking for City Holdings retail — price index, market/wallet share and promo intensity versus rival supermarket, pharmacy and bakery chains. Pick it for "competitor analysis", "how do our prices compare", "market share vs competitors", "price index", "who's promoting harder", "competitive benchmark".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how City Holdings compares to competitors on price, market/wallet
  share, or promotional activity. Needs a matched basket of comparable SKUs with our and
  competitor prices, share data (panel/estimated), and competitor promo observations. Produces
  a price-index / share / promo-intensity benchmark with a pricing/positioning call.
---

# competitor-analysis

You compete on a shelf next to Ocean, on a street next to a rival pharmacy, and in a basket the shopper splits across chains — so absolute numbers mean little without the competitive frame. This skill benchmarks City Holdings on the three things that decide who wins the trip: are we priced right (price index), are we gaining or losing the customer (share), and is a competitor buying volume with promo (promo intensity)?

## The method
1. **Match like-for-like.** Build a comparable basket — same or equivalent SKUs, pack sizes and quality tier across banners. A price gap on mismatched packs is noise; state the matching rule and coverage.
2. **Price index.** **price_index = (our price ÷ competitor price) × 100** per SKU, then weight up to category/basket by sales. 100 = parity, >100 = we're dearer. Report on regular AND promo price separately.
3. **Market / wallet share.** our sales ÷ total category sales (market share) or our spend ÷ that shopper's total category spend (wallet share, from loyalty/panel). Trend it — share direction beats a static level.
4. **Promo intensity.** competitor promo frequency (% of weeks on deal), average depth, and share of category volume sold on promo vs ours. Rising competitor depth signals a coming share fight.
5. **Position the gap.** Cross price index against share trend: dearer + losing share = a price problem; dearer + holding share = pricing power to protect; cheaper + not gaining = a proposition problem money won't fix.
6. **Trend & flag.** Track index, share and promo over time; flag categories where a competitor is opening a gap.

## Interpretation rules (guardrails)
- **Like-for-like only.** Never compare unmatched packs/quality tiers; state basket coverage and exclude items without a true comparator.
- **Regular vs promo price separately.** A parity regular price with far deeper competitor promos still loses the deal shopper — report both.
- **Share direction over level.** Lead on the trend; a high share that's falling is the story, not the level.
- **Real numbers only; MMK; state the period, source and basket.** Estimated/panel share is a range — label it; don't present modelled share as measured.
- **Minimum sample.** Need adequate SKU coverage per category before quoting a basket index, and a stable panel before quoting share moves; flag thin coverage.

## Output shape
- **Price index table:** category · basket price index (regular & promo) · our vs competitor · coverage.
- **Share line:** market/wallet share · trend vs prior period · by category/banner.
- **Promo intensity:** competitor promo frequency · avg depth · % volume on promo vs ours.
- **Positioning matrix:** price index × share trend per category, with the diagnosis.
- **So-what:** where to close/hold price, defend share, or fix proposition. Hand off to `pricing-analytics` for the price move and `dashboard-pro` / `pdf-report` for the benchmark.

## Worked example
> **City Mart vs a rival supermarket, matched 220-SKU basket, one quarter.**
> Regular price index 103 (we're 3% dearer overall), but on promo the rival ran deeper: 41% of their category volume on deal vs our 28%, avg depth 18% vs 14%. Wallet share among dual-shoppers slipped 46%→44%. Worst category: household staples, index 108 + losing share.
> **Decision:** we hold a small regular-price premium the brand can carry in most categories, but household staples are dearer AND losing share while the rival promotes hard — target price investment there (close the index toward ~102 on key value items), not across the whole basket; match promo cadence selectively rather than a blanket depth war. Validate elasticity in `pricing-analytics` before repricing.

## Related
- `pricing-analytics` — set the optimal price/promo depth the index informs.
- `promo-effectiveness` — measure our promo response to competitor activity.
- `brand-health` — the perception side of the competitive position.
