---
name: markdown-optimization
when: on_intent
description: Clearance/markdown decisions for retail — find aged stock, measure sell-through, and recommend the discount depth that clears units before expiry/season-end without destroying more margin than needed at City Mart / Ocean. Pick it for "aged stock", "what to mark down", "clearance discount", "sell-through", "reduce to clear".
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks what to mark down, how deep to discount to clear, about aged
  or slow-selling stock, sell-through or shelf-life risk. Needs SKU-store stock with age/received
  date (and expiry for perishables), recent sell-through rate, unit cost and margin. Produces an
  aged-stock list with a recommended markdown depth and clearance forecast.
---

# markdown-optimization

Stock that won't sell at full price is a decaying asset — perishables spoil, seasonal lines strand, and every day of shelf space is opportunity cost. Markdown optimisation decides *which* stock to clear, *when*, and at *what depth*: deep enough to clear the units in the time left, shallow enough to protect margin. For City Mart's fresh and Ocean's general-merchandise ranges, disciplined markdown is the difference between recovering cost and writing off inventory.

## The method
1. **Age the stock.** Per SKU-store, days-on-hand = today − received/first-receipt date; for perishables, days-to-expiry. Flag stock past a category age threshold (fresh: days-to-expiry <= shelf-life buffer; ambient/GM: age > season or > N weeks cover).
2. **Sell-through & cover.** sell_through = units_sold ÷ units_received (to date). weeks_of_cover = on_hand ÷ recent units/week. High cover + low sell-through + advancing age = clearance candidate.
3. **Time budget.** days_to_clear_deadline = expiry date OR season-end OR planogram exit. Required clearance rate = on_hand ÷ days_left.
4. **Estimate the discount to hit the rate.** From the SKU's (or category's) historical price-response, pick the shallowest markdown whose expected uplifted rate >= required rate. Absent an elasticity, use a category markdown ladder (e.g. 20% → 30% → 50%) and step deeper only if the interim sell-through misses.
5. **Margin-aware recovery.** For each candidate depth compute expected recovered value = expected_units_cleared × (price × (1−depth)) and compare against the write-off/salvage value of unsold units. Choose the depth that maximises recovered value net of the shrink you'd otherwise take — not the depth that clears fastest.

## Interpretation rules (guardrails)
- **Clear the units, protect the margin — in that order for perishables, reversed for ambient.** A fresh SKU 2 days from expiry: any recovery beats a total write-off, go deep early. A slow ambient SKU with months of runway: start shallow, step down.
- **Sell-through = units sold ÷ units received.** Compute over the life-to-date of the batch, not a fixed calendar window, or a recently-received line looks falsely dead.
- **Don't over-discount what would clear anyway.** Check the natural sell-through first — if required rate <= current rate, no markdown is needed. The costliest error is discounting sellable stock.
- **Real numbers only.** Exclude returns/voids; use net on-hand (physical minus committed); state the deadline and unit cost so the recovery math is auditable.
- **Minimum sample.** Base an elasticity-driven depth on >=30 observations of prior markdowns for the SKU/category; otherwise use the category ladder and label the depth "rule-based".

## Output shape
- **Aged-stock list:** sku · store · on-hand · days-on-hand / days-to-expiry · sell-through % · weeks-of-cover · tied-up cost (MMK).
- **Recommendation per SKU:** required clearance rate · recommended markdown depth · expected units cleared · expected recovered value vs write-off.
- **KPIs:** total at-risk stock value, recoverable value at recommended depths, margin given up.
- **So-what:** the markdown action list, sequenced by expiry urgency. Hand off to `dashboard-pro` for an interactive clearance board, or `excel-workbook` / `pdf-report` for the markdown sign-off pack.

## Worked example
> **Ocean, imported chilled yoghurt (4 SKUs), 12 stores.** 3,100 units on hand, **5 days to expiry**, recent rate 210 units/day → required 620/day to clear. Current sell-through 44%. Category markdown history shows −30% roughly doubles daily rate, −50% ~triples.
> **Decision:** −30% clears ~4 days of the 5 (still ~500 units short); **go −50% now** — expected to clear ~2,800 units at MMK 1,650 (vs cost MMK 1,400, still above cost) and salvage-donate the residual, recovering ~MMK 4.6m against a near-total write-off. For the ambient season-end blankets (14 weeks cover, no expiry) start at −20% and step only if week-2 sell-through misses.

## Related
- `sku-velocity-abc` — dead-stock flags feed straight into this clearance queue.
- `promo-effectiveness` — promo (drive traffic) is a different objective from markdown (clear stock); don't confuse the ROI logic.
- `store-comparison` — spot stores over-holding the same aged SKU.
