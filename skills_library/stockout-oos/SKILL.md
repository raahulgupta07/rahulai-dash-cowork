---
name: stockout-oos
when: on_intent
description: Out-of-stock / lost-sales analysis — OOS rate by SKU/store/distributor, estimated lost revenue in MMK, and root cause (demand spike, replenishment gap, supply/allocation, phantom stock). Finds where Pahtama distribution and City Mart/Ocean shelves are running dry and what it costs.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks "where are we out of stock", "OOS / OSA rate by SKU or store", "how much
  sales are we losing to stockouts", "why did this SKU go OOS", "on-shelf availability", "lost sales /
  missed off-take". Needs: dated stock-on-hand or availability flags per SKU×store, sales/off-take,
  a demand baseline (from `demand-forecast`), lead-time. Produces: OOS-rate ranking, estimated lost
  revenue, and a root-cause tag per stockout to drive corrective ordering/allocation.
---

# stockout-oos

A stockout is a silent sale lost — the outlet still opens, the shelf tag is there, but the carton isn't, so
the shopper buys a competitor's brand or walks. Across hundreds of City Mart/Ocean stores and thousands of
Pahtama-served outlets these gaps compound into millions of MMK of invisible lost off-take every month, and
they poison the demand history (a zero looks like "no demand"). This skill measures on-shelf availability,
puts a MMK figure on the lost sales, and tags each stockout with a cause so the fix lands on the right lever
— order more, replenish faster, fix allocation, or correct phantom inventory.

## The method
1. **Define OOS at a grain.** A SKU×store×day is OOS if on-hand ≤ 0 (or availability flag = 0, or zero-sales
   despite a live listing and positive expected demand). OOS rate = OOS SKU-days ÷ total listed SKU-days;
   on-shelf availability OSA = 1 − OOS rate.
2. **Rank the gaps.** OOS rate by SKU, by store, by distributor/territory, by category — surface the worst
   cells, not just the org average. Weight by SKU velocity so a fast-mover gap outranks a slow-mover gap.
3. **Estimate lost sales.** For each OOS period, `lost_units = expected_daily_demand × OOS_days` (baseline
   from `demand-forecast`, or the SKU's own non-OOS trailing average). `lost_revenue = lost_units × price`.
   Sum by SKU/store/territory.
4. **Root-cause each stockout.** Tag as: **demand spike** (sales ran hot vs plan — forecast miss),
   **replenishment gap** (order late/short — check ROP vs lead-time), **supply/allocation** (DC itself was
   out, or under-allocated to this store), or **phantom stock** (system on-hand > 0 but real shelf empty).
5. **Quantify the recoverable slice.** Separate structurally-lost (product discontinued) from recoverable
   (fixable by ordering/allocation) so the MMK number is actionable.

## Interpretation rules (guardrails)
- Real numbers only; **never treat OOS-suppressed zeros as true zero demand** — that is the core reason to run this before trusting `demand-forecast`.
- State the **period and lead-time units**; an OOS-day count needs a clear day grain.
- Handle listed-but-never-stocked SKUs (distribution gap, not a stockout) separately — that's `outlet-coverage`, not OOS.
- Don't attribute a zero-sales store to OOS without an availability/on-hand signal — it may simply be a non-buying outlet.
- Lost-sales is an estimate — state the baseline method and give a range, don't present a false-precise MMK figure.
- A high OOS rate on a tiny-velocity SKU is cosmetically alarming but low-MMK — always rank by lost revenue, not raw rate.

## Output shape
- **Headline:** overall OSA % + total estimated lost revenue (MMK, with range) for the period.
- **Tables:** worst SKUs and worst stores/territories by lost revenue; root-cause mix (% of lost MMK per cause).
- **Chart:** OOS rate trend + lost-revenue Pareto (hand to `visualization-builder` / `pareto-8020`).
- **So-what:** the top corrective action per cause; hand ordering fixes to `replenishment`, safety-stock fixes to `inventory-optimization`, coverage gaps to `outlet-coverage`. Exec brief → `pdf-report`.

## Worked example
> **User:** "How much are we losing to stockouts on beverages across City Mart last month, and why?"
>
> OSA = 93.1% (OOS rate 6.9% of SKU-days). Estimated lost off-take ≈ **41,200 units ≈ 88M MMK** [72–104M].
> Root-cause mix by lost MMK: replenishment gap 54%, demand spike 27%, phantom stock 12%, DC allocation 7%.
> Worst cell: Star Cola 1.5L in 9 stores, ~18M MMK lost, all replenishment-gap (ordered below ROP into a 3-day lead-time).
>
> **So what:** the recoverable ~66M MMK is mostly a min-max problem — raise ROP/safety stock on the top 12
> fast-movers and tighten reorder discipline; phantom stock needs a cycle-count at 6 stores. Feed the ROP
> fixes to `inventory-optimization` and the reorder plan to `replenishment`.

## Related
- `demand-forecast` (skill) — supplies the expected-demand baseline for lost-sales; this skill de-biases its history.
- `inventory-optimization` (skill) — fixes the safety-stock/ROP causes of replenishment-gap stockouts.
- `replenishment` (skill) — turns the corrective signal into revised orders and allocation.
