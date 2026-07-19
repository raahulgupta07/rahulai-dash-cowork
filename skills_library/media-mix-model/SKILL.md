---
name: media-mix-model
when: on_intent
description: Media-mix / marketing-mix analysis for City Holdings retail — decompose sales into each channel's contribution and recommend an optimal budget allocation across TV, radio, in-store, loyalty CRM, social and print. Pick it for "media mix", "channel contribution", "optimal budget allocation", "where should we spend marketing", "diminishing returns".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how much each marketing channel contributes to sales or how to
  reallocate the marketing budget across channels for a City Holdings banner. Needs a time
  series of sales, spend by channel, price/promo and seasonality controls over enough periods.
  Produces a channel-contribution decomposition and a reallocation recommendation with response
  curves.
---

# media-mix-model

Every channel claims the sale, so their attributed numbers sum to more than 100% — a media-mix model instead decomposes actual sales into a base (what sells with zero marketing) plus each channel's true incremental contribution, accounting for saturation and carryover. For City Holdings spending across TV, radio, in-store, loyalty CRM, social and print, it answers the only budget question that matters: move the next MMK from where, to where.

## The method
1. **Assemble the time series.** Sales per period with spend by channel, plus controls: price, promo depth, seasonality, holidays, weather/events. More periods than channels — thin history can't separate channels.
2. **Model adstock (carryover).** Marketing effect decays over weeks; apply an adstock transform per channel (geometric decay rate) so this week's TV still credits next week's sales.
3. **Model diminishing returns.** Apply a saturation curve (log or Hill) per channel — the 100th million MMK returns less than the first. This is what makes reallocation meaningful.
4. **Decompose.** Fit sales = base + Σ channel_contribution; report each channel's incremental sales and % of total. Base + channels = 100% (no double counting).
5. **Channel MROI.** contribution_margin ÷ channel_spend per channel (ties to `marketing-roi`) — value per MMK at current spend.
6. **Optimise.** Using the response curves, find the allocation that maximises total contribution for the fixed budget — shift MMK from channels past their saturation point (low marginal return) to channels still on the steep part. Report marginal return at the recommended point.

## Interpretation rules (guardrails)
- **Contribution, not attribution.** Report incremental decomposition that sums to 100% with base — never stacked last-click attribution that double-counts.
- **Marginal, not average, drives reallocation.** A channel with high total contribution can still be the wrong place for the NEXT kyat if it's saturated; recommend on marginal return.
- **Correlation ≠ causation.** Spend often rises with seasonality/promos — controls must be in the model or contributions are inflated; state the controls.
- **Real numbers only; MMK; state the period and model form** (adstock/saturation assumptions). Flag channels with too little spend variation to estimate.
- **Minimum sample.** Need many periods relative to channels and real spend variation; call results directional, not point-precise — MMMs give ranges.

## Output shape
- **Contribution decomposition:** base % + each channel's incremental sales & % (sums to 100%).
- **Response curves:** per channel, with current spend point and marginal return marked.
- **Reallocation table:** channel · current spend · recommended spend · Δ · expected contribution gain (MMK).
- **So-what:** the specific budget shift and the expected lift. Hand off to `marketing-roi` for per-channel payback and `dashboard-pro` / `pdf-report` for the plan.

## Worked example
> **City Mart, 18 months weekly, 5 channels.**
> Base (no marketing) = 68% of sales. Contributions: loyalty CRM 12%, in-store 9%, TV 6%, radio 3%, social 2%. Response curves show TV saturated (marginal return ~0.7×) while loyalty CRM and in-store are still on the steep slope (marginal ~2.4× / ~1.9×).
> **Decision:** hold total budget, cut ~MMK 20m from TV (past saturation, low marginal return) and split it into loyalty CRM and in-store where the next kyat still returns ~2×; expected incremental contribution +MMK ~28m/quarter. Treat as directional and confirm with a live holdout before locking the annual plan.

## Related
- `marketing-roi` — per-channel MROI that feeds and cross-checks the mix.
- `campaign-performance` — campaign-level uplift the model aggregates.
- `pricing-analytics` — price/promo effects that must be controlled for in the mix.
