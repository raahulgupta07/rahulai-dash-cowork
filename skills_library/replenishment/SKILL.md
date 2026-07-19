---
name: replenishment
when: on_intent
description: Replenishment planning — what to order, how much, and when, using min/max, lead-time cover and demand forecast, plus allocation of constrained stock across stores. Drives day-to-day ordering for Pahtama Group distribution and City Mart/Ocean store replenishment.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks "what should I order today / this week", "generate the replenishment / order
  proposal", "how much to send each store", "which SKUs need reordering now", "days of cover", "allocate
  limited stock across outlets", "top-up to max". Needs: current on-hand & in-transit per SKU×location,
  ROP/min-max & EOQ (from `inventory-optimization`), demand forecast, lead-time, pack/MOQ, DC available
  stock. Produces: a per-SKU×location order proposal (qty + timing) and a fair allocation when stock is short.
---

# replenishment

This is the daily heartbeat of distribution: for every SKU at every DC and store, decide whether to order,
how much, and when it must ship to arrive before the shelf runs dry. Get the cadence right and Pahtama's
outlets and City Mart's aisles stay full without cash piling up as overstock; get it wrong and you oscillate
between stockouts and dead stock. This skill converts the stock policy (`inventory-optimization`) and the
demand plan (`demand-forecast`) into a concrete, shippable order proposal — and when the DC can't cover
everything, allocates the scarce stock fairly across stores instead of first-come-first-served.

## The method
1. **Compute net requirement per SKU × location.** `position = on_hand + in_transit − backorders`. If
   `position ≤ ROP` (or ≤ Min), an order is due.
2. **Order quantity.** Order-up-to-max: `order_qty = Max − position` (Max = ROP + EOQ), OR lead-time-cover:
   `order_qty = demand_over(LT + review_period) + SS − position`. Round up to case/pallet, respect MOQ, and
   cap by shelf-life days-of-cover.
3. **Time it.** Order must be placed `LT` before the position hits SS. Report the order-by date and the
   expected receipt date. Days-of-cover = `position ÷ daily_demand`.
4. **Allocate when DC stock is short.** If total store requirement > DC available, allocate proportionally to
   need (or by days-of-cover equalization / fair-share), protecting A-items and high-OOS-risk stores; never
   let one store's full top-up starve five others.
5. **Emit the proposal.** Per line: SKU, location, on-hand, position, ROP/Max, order qty, order-by date,
   receipt date, days-of-cover after. Flag exceptions (below SS now, expiry-capped, allocation-cut).

## Interpretation rules (guardrails)
- Real numbers only; never propose an order for a SKU with no demand signal — flag for manual review.
- Always net **in-transit and backorders** before ordering — ignoring in-transit double-orders and creates overstock.
- State **period and lead-time units** consistently; the order-by date is only right if LT units match the demand grain.
- Respect **shelf life** — an order-up-to-max that exceeds sellable-before-expiry cover is wrong for FMCG.
- Honour **MOQ and pack rounding**, but show the raw need too so the rounding cost is visible.
- When allocating short stock, make the rule explicit (proportional / days-of-cover) and show who got cut — no silent starvation.
- Distinguish a genuine reorder from a **forecast spike** — don't chase a one-off promo bump into permanent higher stock.

## Output shape
- **Headline:** number of SKU×location lines due to order, total order value (MMK), and any allocation shortfall.
- **Order proposal table:** per line — position, ROP/Max, order qty, order-by & receipt date, days-of-cover after, exception flag.
- **Allocation view:** when short — DC available vs requested, each store's allocated qty and cut %.
- **So-what:** the urgent-today subset; hand the planning model to `excel-workbook`, the exec summary to `pdf-report`, and loop back to `inventory-optimization` if ROP/SS look mis-set.

## Worked example
> **User:** "Generate this week's replenishment for cooking oil across the 20 City Mart stores; the DC is short."
>
> 14 of 20 stores below ROP; total need 3,900 cartons, DC available only **2,600**. Proportional-to-need
> allocation with A-item protection → each short store gets ~67% of its top-up, receipt in 2 days.
> Store-7 (OOS-risk, 0.4 days cover) protected to 100%. Total order value ≈ **125M MMK**; 6 stores deferred
> to next cycle (still >4 days cover).
>
> **So what:** ship the 2,600 cartons today on the allocation table; expedite the DC's own inbound to clear
> the 1,300-carton gap before next week. The recurring shortfall says DC-level ROP is set too low — refer to
> `inventory-optimization`.

## Related
- `inventory-optimization` (skill) — supplies the ROP/Max/EOQ and safety stock this ordering executes against.
- `demand-forecast` (skill) — the forward demand that sizes lead-time cover and order quantity.
- `stockout-oos` (skill) — flags where replenishment gaps caused lost sales, closing the loop on order discipline.
