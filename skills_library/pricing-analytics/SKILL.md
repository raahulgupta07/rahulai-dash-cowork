---
name: pricing-analytics
when: on_intent
description: Pricing analytics for City Holdings retail — price elasticity, optimal price and promo depth for City Mart / Ocean / City Care SKUs and categories. Pick it for "price elasticity", "optimal price", "should we raise/cut price", "how deep should the discount be", "price sensitivity", "promo depth".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks about price sensitivity, the right price, or the right discount
  depth for a City Holdings SKU/category. Needs price and unit-sales history with enough price
  variation (regular changes and/or promos), plus unit cost/margin. Produces an elasticity +
  profit-optimal price / promo-depth readout with a reprice call.
---

# pricing-analytics

Price is the fastest lever on profit and the easiest to get wrong — a cut that doesn't move enough volume just donates margin, and a rise on a sensitive SKU quietly sheds units. This skill measures how City Holdings shoppers actually respond to price (elasticity) and turns that into the profit-optimal price and promo depth, so repricing and discount decisions rest on demand, not on gut feel or matching the competitor blindly.

## The method
1. **Assemble price-volume history.** Units and price per SKU/store/week, with promo flags, cost/margin, and controls (seasonality, competitor price, distribution). You need real price VARIATION to estimate response.
2. **Estimate elasticity.** **elasticity = %Δquantity ÷ %Δprice** (log-log regression of units on price + controls gives it directly). Elastic (|e|>1) = volume-sensitive; inelastic (|e|<1) = pricing power. Report the confidence, not just the point.
3. **Find the profit-optimal price.** For a linear/constant-elasticity demand curve, profit peaks where marginal revenue = marginal cost; for constant elasticity e, optimal_price = cost × e ÷ (e+1) (valid only for |e|>1). Report the profit curve around current price, not just the peak.
4. **Promo depth.** Model units vs discount depth (promo elasticity is usually higher than regular). incremental_margin(depth) = incremental_units(depth) × unit_margin_at_that_price − discount_given_away. The best depth maximises incremental margin, which is often shallower than merchandising wants.
5. **Cross-effects.** Check cannibalisation of siblings and pantry-loading/pull-forward (ties to `promo-effectiveness`) — SKU-level optimum can be category-level loss.
6. **Segment.** Elasticity differs by category, store format and shopper segment; price/promo by cluster, not one rule.

## Interpretation rules (guardrails)
- **Elasticity needs real price variation.** With little price movement in the data the estimate is unstable — state the variation and flag low-confidence SKUs; don't over-precision.
- **Optimise on profit (margin), not revenue or volume.** A revenue-maximising price loses money; report the margin-optimal price and the profit curve.
- **Net of cannibalisation and pull-forward.** Evaluate at category level and include the post-promo dip — an SKU-optimal price can be a category loser.
- **Real numbers only; MMK; state the period, controls and the demand form assumed.** Don't extrapolate the optimum far outside the observed price range.
- **Minimum sample.** Need enough price points/promo events (and units) per SKU before quoting elasticity or an optimum; below that, category-level or indicative only.

## Output shape
- **Elasticity table:** SKU/category · elasticity · confidence · elastic/inelastic · current price & margin.
- **Optimal price:** current vs profit-optimal price · expected Δunits · Δmargin (MMK) · profit curve.
- **Promo depth:** incremental margin by depth · recommended depth · net-of-cannibalisation note.
- **So-what:** the reprice / discount-depth decisions and expected margin impact. Hand off to `promo-effectiveness` for promo validation, `competitor-analysis` for the price frame, and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Mart, two SKUs.**
> Premium imported coffee: elasticity −0.6 (inelastic, pricing power) at MMK 12,500 — a +5% price rise loses ~3% units but lifts margin ~MMK 4m/quarter → **raise price**. Own-label rice 5kg: elasticity −1.9 (highly elastic), currently promoted at −20%; modelling shows −12% depth captures ~85% of the volume lift while giving away far less margin, and −20% pantry-loads (week-after dip −15%).
> **Decision:** raise the coffee price (inelastic, unmissed margin) and cap the rice promo at ~12% not 20% — the deeper cut buys mostly pull-forward and cannibalises full-price rice, so shallower depth earns more incremental margin. Confirm the rice call in `promo-effectiveness` with a control before rolling out.

## Related
- `promo-effectiveness` — validate promo depth with incremental/ROI measurement.
- `competitor-analysis` — the competitive price index that bounds the reprice.
- `margin-bridge` — trace the margin impact of price/mix moves.
