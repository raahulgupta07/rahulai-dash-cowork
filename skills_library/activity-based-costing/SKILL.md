---
name: activity-based-costing
when: on_intent
description: Activity-based costing (ABC) for City Holdings — trace overhead through cost pools to activities, set activity driver rates, then cost each product/customer/channel by its real activity consumption, and contrast with traditional single-driver allocation. Cost/management-accounting routine for "what does this SKU/customer truly cost to handle".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks for activity-based costing, true cost-to-serve/handle, how overhead should be
  traced by activity, or why ABC differs from a flat/traditional allocation. Needs overhead by cost pool +
  an activity driver per pool (orders, picks, deliveries, setups, invoices) + each object's driver volume.
  All MMK. Produces activity rates, ABC cost per object, and an ABC-vs-traditional comparison.
---

# activity-based-costing

A flat "overhead = 8% of revenue" charge lies whenever products or customers consume support work very
differently — many small orders, frequent deliveries, lots of returns. ABC traces City Holdings' overhead
through the activities that actually cause it (picking, delivering, invoicing, setups) and charges each
product/customer by what it truly consumes. It often flips a traditional-costing "winner" into a loss-maker.

## The method
1. **Build cost pools.** Group overhead into activity pools (warehousing/picking, delivery, order-processing,
   invoicing/credit, merchandising, setups) with each pool's MMK for the period.
2. **Pick an activity driver per pool** — the thing that causes it: picks, deliveries/drops, orders,
   invoices, setup hours, facings. One driver per pool; state it.
3. **Activity driver rate** = pool cost ÷ total driver volume. E.g. delivery pool 640m MMK ÷ 32,000 drops =
   20,000 MMK per drop.
4. **Cost the object** — for each product/customer/channel, sum (driver rate × its consumption of each
   activity). That's its activity-based overhead; add direct cost for full cost.
5. **Contrast with traditional** — recompute the same overhead spread by ONE volume/revenue driver and show
   the delta per object. The gap = the cross-subsidy ABC exposes (small-order customers subsidised by big ones).
6. **Act on the delta:** high-activity/low-value objects are the true cost sinks — reprice, set minimums, or
   re-route, don't just cut the headline overhead.

## Interpretation rules (guardrails)
- Real numbers only; never invent a pool cost or a driver volume. Estimated driver counts → label them.
- **One driver per pool, stated** — the driver choice IS the model; a wrong driver just moves the lie.
- **Don't double-count:** an activity cost is in one pool; direct costs are never pooled.
- ABC totals must reconcile to the same total overhead as the traditional method — only the *distribution*
  differs; if totals don't match, a pool or driver is wrong.
- ABC reveals cost, it doesn't set price — an unprofitable small-order customer may still be kept for strategy.
- Currency = MMK; state period and whether pools are actual or budgeted. Keep pools few and material — don't
  over-engineer 40 micro-pools when 6 explain the cost.

## Output shape
- Cost-pool → activity-driver → rate table, footing to total overhead.
- ABC cost per product/customer/channel, and an ABC-vs-traditional delta table (who's over/under-charged today).
- KPI tiles: overhead traced %, biggest cross-subsidy (MMK), count of objects that flip sign under ABC.
- A repricing/minimum-order candidate list. For a file, hand off to `excel-workbook` or `pdf-report`.

## Worked example
> **"What does a small-drop grocery account really cost to serve?"** 6 pools; delivery 20,000 MMK/drop,
> order-processing 3,500 MMK/order, invoicing 2,100 MMK/invoice. A small outlet placing 40 small orders/month
> looks profitable at 8%-of-revenue traditional overhead (0.9m MMK) but ABC charges 2.7m MMK — its net flips
> to −1.1m. Big flagship accounts were subsidising it. **Decision:** minimum order size + consolidated weekly
> delivery moves the outlet back to positive; ABC found the cross-subsidy a flat % had buried. Feed to
> `customer-profitability`.

## Related
- `cost-allocation` — the single-driver traditional method ABC refines and is compared against.
- `customer-profitability` / `product-profitability` — consume ABC costs for true net margin.
- `route-to-market` — the delivery/coverage activities that dominate the cost pools.
