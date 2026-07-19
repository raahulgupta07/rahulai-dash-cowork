---
name: inventory-optimization
when: on_intent
description: Set safety stock, reorder point and order quantity (EOQ) per SKU×location to balance service level against holding cost — sizing inventory across Pahtama Group distribution centres and City Mart/Ocean stores. Turns a demand forecast + lead-time into the right stock to hold.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks "how much safety stock", "what's the reorder point / min-max", "EOQ /
  optimal order size", "are we overstocked / understocked", "what service level can we hold", "how much
  working capital is tied in inventory", "which SKUs are dead stock / at expiry risk". Needs: demand mean
  & variability (from `demand-forecast`), lead-time & its variability, holding & ordering cost, target
  service level, current on-hand. Produces: per-SKU×location safety stock, ROP, EOQ, over/under flag.
---

# inventory-optimization

Holding stock is a bet: too little and Pahtama misses the sale when a Yangon outlet reorders; too much and
cash is frozen in a DC while FMCG dating clocks down toward expiry. This skill sizes that bet per SKU and
location — the safety stock that buys a target service level, the reorder point that triggers before you run
dry, and the order quantity that minimizes the combined holding + ordering cost. It is the bridge between
"how much will sell" (`demand-forecast`) and "what to order now" (`replenishment`).

## The method
1. **Gather the inputs per SKU × location.** Mean demand `d` and demand std `σ_d` per period (from
   `demand-forecast`), lead-time `LT` and its std `σ_LT`, unit cost, holding cost rate `h` (annual % of unit
   cost — carrying, capital, spoilage), ordering/replenishment cost `S`, target service level (cycle service, e.g. 95%).
2. **Safety stock.** `SS = z × √(LT×σ_d² + d²×σ_LT²)` where `z` = the service-level factor (95% → 1.645,
   98% → 2.05). If lead-time is stable, it collapses to `z×σ_d×√LT`.
3. **Reorder point.** `ROP = d×LT + SS` — order when on-hand crosses this. Min = ROP; Max = ROP + EOQ (min-max).
4. **Order quantity (EOQ).** `EOQ = √(2×D×S / (h×unit_cost))` with `D` = annual demand. Round to case/pallet
   pack size; respect MOQ and shelf-life (never order more than sells before expiry).
5. **Service vs holding trade-off.** Show the curve — the marginal safety stock (and MMK) each extra service
   point costs. Recommend the knee, not blind 99%.
6. **Over/under diagnosis.** Compare on-hand to ROP/Max and days-of-cover to shelf life: below ROP = understock
   (reorder now), above Max or cover ≫ shelf life = overstock / dead-stock / expiry risk.

## Interpretation rules (guardrails)
- Real numbers only; a SKU with no demand variability estimate → say so, don't invent σ.
- State the **period and lead-time units** (days vs weeks) and keep them consistent — the single most common error.
- Service level must be sensible per tier (A-items 97–99%, C-items 90%); never one blanket number across a 5,000-SKU range.
- Cap order/max stock by **shelf life** for FMCG — an EOQ that outlives the product's dating is wrong.
- Perishable / promo-only / new SKUs need judgment, not textbook EOQ — flag them.
- Distinguish demand variability from supply variability — long, erratic import lead-times often dominate SS more than demand does.

## Output shape
- **Headline:** for the SKU×location — SS, ROP, EOQ, and the service level it buys, plus over/under verdict.
- **Table:** per SKU — mean demand, σ, LT, SS, ROP, Min/Max, EOQ, days-of-cover, on-hand, flag.
- **Trade-off:** service-level vs total-cost (holding + stockout) curve; the recommended point.
- **So-what:** working-capital and expiry implication; hand the min-max to `replenishment`, the planning model to `excel-workbook`, the exec view to `dashboard-pro`.

## Worked example
> **User:** "Set safety stock and reorder point for Ovaltine 400g at the Yangon DC, 95% service."
>
> Weekly demand `d` ≈ 1,800 units, `σ_d` ≈ 420, lead-time 2 weeks (stable), holding rate 22%/yr, order cost
> 60,000 MMK, unit cost 3,500 MMK, annual demand ≈ 93,600.
>
> **SS** = 1.645 × 420 × √2 ≈ **977 units** · **ROP** = 1,800×2 + 977 = **4,577 units** · **EOQ** =
> √(2×93,600×60,000 / (0.22×3,500)) ≈ **4,270 units** (round to full pallet).
> **So what:** reorder ~4,300 units whenever on-hand hits 4,577. Current on-hand 9,100 = ~5 weeks cover,
> above Max — hold the next order, watch dating. Feed ROP/EOQ to `replenishment`.

## Related
- `demand-forecast` (skill) — supplies the demand mean & variability this sizes stock around.
- `replenishment` (skill) — consumes ROP/EOQ/min-max to decide what to actually order and when.
- `stockout-oos` (skill) — when service level is missed, quantifies the lost-sales cost of thin safety stock.
