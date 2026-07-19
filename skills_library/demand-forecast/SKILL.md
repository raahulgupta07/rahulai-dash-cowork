---
name: demand-forecast
when: on_intent
description: SKU/store-level demand forecasting for supply chain — decompose seasonality, trend and promo lift into a forward demand plan that drives ordering across Pahtama Group FMCG distribution and City Mart/Ocean replenishment. Supply-chain framed (feeds ordering), distinct from the generic `forecasting` skill.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks "how much will we sell / ship next month", "demand plan for SKU X
  at store/township Y", "expected units for the promo", "what to order for Thingyan / Thadingyut",
  "base vs uplift", "which SKUs are trending up/down". Needs: dated unit-sales (or secondary/off-take)
  history per SKU×store/distributor, a promo/holiday calendar, lead-time. Produces: a per-SKU×location
  demand forecast (base + seasonal + promo lift) with a band, feeding `replenishment` and `inventory-optimization`.
---

# demand-forecast

Every case Pahtama ships and every carton City Mart reorders starts from a demand number. Guess high and
cash sits as overstock in the Yangon DC and expiry risk climbs; guess low and the outlet goes out-of-stock
and the sale walks to a competitor. This skill turns dated off-take history into a defensible per-SKU,
per-location demand plan — separating the steady base, the Myanmar seasonal shape (monsoon, Thingyan, school
re-open, Thadingyut/Christmas), and the incremental lift a planned promotion or price cut adds — so ordering
is driven by expected demand, not last month copied forward.

## The method
1. **Assemble a clean demand series per SKU × location.** Pull dated units (primary shipments OR secondary
   off-take — state which; secondary is truer demand). Aggregate to a consistent grain (weekly or monthly).
   Need **≥ 6 periods**; **≥ 2 full years** to trust seasonality. Deduplicate before summing.
2. **Decompose.** `demand = base × seasonal_index × trend × promo_lift`. Estimate the base as a
   trailing non-promo average; seasonal index = period avg ÷ overall avg (only with ≥2 cycles); trend from
   the non-promo slope; promo lift = `promo_period_units ÷ modeled_base − 1` from historical promos.
3. **Apply the forward calendar.** Multiply base×trend by next periods' seasonal index, then add lift for any
   scheduled promo/festival (Thingyan mid-Apr, school re-open ~Jun, Thadingyut Oct, Christmas/New-Year).
   Floor at 0.
4. **Band it.** Report `yhat` plus a range (e.g. ±1.5×MAPE or the historical residual spread). Wide band vs
   the value = low confidence — say so.
5. **Convert to an order signal.** Express as units/period and hand the mean + band to `inventory-optimization`
   (safety stock) and `replenishment` (order quantity over lead-time).

## Interpretation rules (guardrails)
- Real numbers only. New SKUs (< 6 periods) and zero-sales-but-listed outlets → say "too little history,
  use analogue SKU / manual planner input", never fabricate a curve.
- State the **period grain** (weekly/monthly) and **lead-time units** explicitly; a monthly forecast can't drive a weekly order.
- Separate **out-of-stock suppressed sales** from true low demand — a zero because the shelf was empty is not zero demand (cross-check `stockout-oos`).
- Don't extrapolate a promo period as base — strip promo weeks before fitting the base/trend.
- Seasonality needs ≥ 2 cycles; otherwise present trend-only and flag festivals as manual overrides.
- Forecast horizon ≤ ~half the history length; refuse absurd horizons.

## Output shape
- **Headline:** forecast units for the SKU×location next N periods + confidence + the dominant driver (trend vs season vs promo).
- **Table:** per SKU×location — base, seasonal index, promo lift, forecast, band.
- **Chart:** history + forecast with the band and promo markers (hand to `visualization-builder`).
- **So-what:** the order implication → hand off to `replenishment` / `inventory-optimization`; planning model to `excel-workbook`; exec brief to `pdf-report`.

## Worked example
> **User:** "How many cartons of Shwe Kaung noodles for the Mandalay distributor over the next 3 months, with the Thingyan promo?"
>
> Series = 24 months secondary off-take, base ≈ 3,200 cartons/mo, gentle +2%/mo trend, April seasonal
> index 1.35, historical Thingyan promo lift +40%.
>
> **Forecast:** Apr **6,050** [5,400–6,700] · May 3,480 · Jun 3,550. April = base 3,264 × season 1.35 ×
> promo 1.40. At ~48,000 MMK/carton that is ~**290M MMK** of April demand.
> **So what:** order to cover ~6,050 April cartons + safety stock over the 2-week lead-time; the May drop-back
> is seasonal, not decline — don't over-order on April's spike. Feed to `replenishment`.

## Related
- `replenishment` (skill) — turns this demand plan into order quantity, timing and store allocation.
- `inventory-optimization` (skill) — sets safety stock / reorder point around the forecast band.
- `forecasting` (skill) — the generic ETS/Holt-Winters engine this specializes for supply-chain ordering.
