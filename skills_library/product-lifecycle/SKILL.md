---
name: product-lifecycle
when: on_intent
description: Classify each City Holdings own-brand/Seasons product into Introduction, Growth, Maturity or Decline from its sales growth and margin trend, and attach the right action per stage. Pick it for "product lifecycle", "which stage is this product", "growth vs mature vs declining", "which products are dying".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks which lifecycle stage products are in, to separate growing from
  declining lines, or what to do at each stage. Needs product sales over time (product,
  revenue MMK and/or units, by period across several periods; optional margin, launch date).
  Produces a per-product stage classification with a stage-appropriate action.
---

# product-lifecycle

Every own-brand and Seasons product moves through a life: it launches, grows, matures, then declines. Managing the portfolio well means knowing each product's stage and acting accordingly — invest behind Growth, defend Maturity margin, and relaunch-or-retire Decline before it drains shelf and cash. This skill reads each City Holdings product's growth and margin trend and places it on the curve, so merchandising and R&D stop treating a dying line like a young one.

## The method
1. **Build the per-product trend.** Revenue (MMK) and units by period over enough periods to see a slope (≥6 periods preferred); compute **period-over-period growth % = (this − prior) ÷ prior × 100** and a smoothed recent trend.
2. **Classify by growth + margin.** Use the curve rules — **Introduction** = launched within N months (state N), low but rising sales; **Growth** = sustained growth (e.g. >15%/period) with healthy margin; **Maturity** = flat growth (±5%), stable/peaking margin, high absolute sales; **Decline** = sustained negative growth and/or eroding margin over consecutive periods.
3. **Confirm with absolute level, not just slope.** A large flat product is Mature; a tiny flat product may be a stalled Introduction — read growth % against absolute MMK.
4. **Attach the action.** Introduction → build distribution/awareness; Growth → invest, protect availability; Maturity → defend margin, optimise cost, extend (variants); Decline → relaunch, harvest, or delist.
5. **Portfolio mix.** Share of revenue in each stage — too much in Decline, or too little in Introduction/Growth, is a portfolio-health warning for the innovation pipeline.

## Interpretation rules (guardrails)
- **Real sales history only, in MMK.** Never fabricate periods; if history is short say "insufficient history to classify", don't guess a stage.
- **Growth AND margin, not one alone.** Rising sales on collapsing margin is not healthy Growth — read both before labelling.
- **State the period grain and 'new'.** Monthly vs quarterly changes the slope; "new/Introduction" = within N months — state N.
- **One dip ≠ Decline.** Require a sustained multi-period downtrend (or clear margin erosion) before calling Decline — seasonality (a Seasons line off-season) is not death.
- **Stage drives action, evidence drives stage.** Don't relabel a product to justify a decision; classify on the data, then act.

## Output shape
- **Stage table:** product · latest revenue (MMK) · recent growth % · margin trend · stage · recommended action.
- **Portfolio mix:** revenue share by stage (Intro / Growth / Mature / Decline).
- **Watchlist:** Decline products with tied-up revenue + the relaunch/harvest/delist call.
- **So-what:** where the portfolio is thin (too little Growth/Intro) or heavy (too much Decline). Hand off to `dashboard-pro`, or `excel-workbook` / `pdf-report`.

## Worked example
> **Seasons beverages, monthly, trailing 12 months.**
> *Seasons Cold Brew* — +22%/mo, margin 39% steady → **Growth** (invest, secure availability). *Seasons Classic Tea* — ±3%, margin 35%, MMK 180M/mo → **Maturity** (defend margin, launch a variant). *Seasons Lychee Soda* — −14%/mo four months running, margin 31%→24% → **Decline**. Mix: 18% Intro/Growth, 62% Maturity, 20% Decline.
> **Decision:** fund cold-brew, hold classic tea and cost-optimise it, and put lychee soda on a relaunch-or-delist decision (check basket pull via `market-basket` first). The thin Intro/Growth share flags the NPD pipeline — see `new-product-pipeline`.

## Related
- `sku-velocity-abc` — velocity/ABC class that complements the lifecycle stage for range calls.
- `demand-forecast` — project the declining/growing trend forward before acting.
- `markdown-optimization` — clear Decline stock this flags for harvest.
