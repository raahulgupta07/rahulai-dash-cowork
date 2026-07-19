---
name: revenue-bridge
when: on_intent
description: Bridge City Holdings' revenue from one period to the next — decompose the change into volume, price, mix, and new/lost/retained customer effects across retail, distribution and the wholesale credit book. Pick this when someone asks "why did revenue move", "was it price or volume", or "which customers drove the change".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks why revenue changed / a revenue bridge or waterfall / price vs volume /
  mix effect / new vs lost vs retained customers, between two periods for a company, channel or the group.
  Needs recognized revenue with units/quantity and unit price by product and customer for BOTH periods (MMK).
  Produces an additive bridge (volume + price + mix + new − lost) that reconciles opening to closing revenue.
---

# revenue-bridge

A revenue number that moved from MMK 8.0bn to 8.6bn tells you nothing until you know WHY. This skill splits the
change into the levers management can act on: sold more units (volume), charged more per unit (price), shifted
toward richer/poorer products or customers (mix), and won or lost customers (new/lost). For a distributor whose
wholesale customers buy on credit, the new/lost split is also an early credit signal — revenue "growth" that is
really one big new credit customer is a very different story from broad-based volume. The bridge must be additive
and tie exactly back to the reported change.

## The method
1. **Anchor on recognized revenue** — use earned revenue (from `revenue-recognition`), not billed or collected,
   for both the base and comparison period; exclude credit notes and disputes consistently.
2. **Volume effect** — `(units_now − units_base) × price_base`, held at base price. Pure quantity change.
3. **Price effect** — `(price_now − price_base) × units_now`, held at current volume. Pure rate change.
4. **Mix effect** — the residual from shifts in the product/customer composition:
   `mix = Σ (share_now − share_base) × (margin_or_price_of_line − group_avg) × total_units`, or compute as the
   plug that makes volume + price + mix reconcile at the line level. State the decomposition order used.
5. **Customer movement** — split revenue into **retained** (in both periods), **new** (only now, +), and
   **lost** (only base, −). `net_customer_effect = new − lost`; retained flows through volume/price/mix.
6. **Reconcile** — opening + volume + price + mix + new − lost = closing revenue, to the MMK. Any gap = an
   unallocated bucket, shown explicitly, never hidden.

## Interpretation rules (guardrails)
- Real numbers only; MMK; state both periods and that the base is recognized (earned) revenue.
- **The bridge MUST reconcile** opening→closing exactly; a non-zero residual is labelled "unexplained", not smeared.
- **Price and volume are order-dependent** — fixing volume at base price vs current changes the split; pick one
  convention (base-price volume, current-volume price) and state it.
- **New/lost is at the customer grain** — a customer who merely bought less is retained-with-negative-volume, NOT lost.
- Never fabricate a unit count or unit price; if quantity is missing for a line, treat it as price-only and flag it.
- A revenue rise driven mostly by ONE new wholesale customer is a concentration/credit flag — surface it, don't bury it in "new".

## Output shape
- A waterfall: opening → +volume → +price → ±mix → +new → −lost → closing, with MMK on each step.
- A driver table by channel/company and the top ± customers by contribution.
- KPI tiles: total change (MMK and %), and the price/volume/mix/customer split as shares.
- For a file, hand off to `excel-workbook` (bridge model + driver detail) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"Why did City Care wholesale revenue rise 600m MMK vs last quarter?"** Bridge: +820m volume (broad
> re-order lift), +150m price (list uplift), −210m mix (shift toward low-margin staples), +90m new customers,
> −250m lost. Closing reconciles. But 70m of the +90m "new" is a single new credit customer, Ayeyar Trading.
> **Decision:** growth is real and volume-led (healthy), but the −250m lost needs a churn/collections review and
> the new Ayeyar exposure should go through `credit-risk-scoring` before its limit is raised. Feed lost customers
> into `collections-analysis`.

## Related
- `revenue-recognition` — supplies the earned-revenue base the bridge decomposes.
- `credit-risk-scoring` — vet the new/large wholesale customers the bridge surfaces.
- `collections-analysis` / `dso-analysis` — investigate the lost-customer and slow-paying tail.
