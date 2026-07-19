---
name: cost-allocation
when: on_intent
description: Allocate City Holdings' shared and overhead costs (corporate, IT, warehousing, finance) to companies, departments and products by an explicit driver — revenue, headcount or floor area. Core cost/management-accounting routine when someone asks "what does group overhead cost each business" or "spread these shared costs fairly".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to allocate/spread/apportion shared, indirect or overhead costs across
  companies, departments, products or outlets by a driver (revenue, headcount, sqft, transactions). Needs
  a pool of costs to allocate + a driver measure per receiving unit. All MMK. Produces an allocation table
  (pool → driver rate → cost per unit), a fully-loaded cost per business, and the basis stated explicitly.
---

# cost-allocation

Group overheads (head-office finance, IT, group marketing, shared warehousing) don't belong to any one
City Holdings business, yet every fair P&L and product margin needs them spread back. This skill turns a
lump of shared cost into a defensible per-company / per-department / per-product charge using a stated
driver — so retail, distribution and F&B each carry their honest share and nobody games the number.

## The method
1. **Define the cost pool.** Sum the shared/overhead cost to allocate for the period (MMK), and confirm it
   is genuinely shared — direct costs stay with their owner, never pooled.
2. **Pick ONE driver per pool** that causes the cost: revenue (general management), headcount (HR/payroll
   admin), floor area sqft (rent/utilities), transactions (IT/POS). State it; a wrong driver = a wrong answer.
3. **Compute the driver rate** = pool ÷ total driver units. E.g. allocation rate = 420m MMK ÷ 8,000 staff
   = 52,500 MMK per head.
4. **Allocate** to each unit = rate × that unit's driver units. Sum of allocations must equal the pool to
   the MMK (reconcile — a residual means a driver total is wrong).
5. **Load the cost** onto each business's direct cost to get a fully-loaded cost, then a fully-loaded margin.
6. **Multi-pool / step-down** where a service department serves other service departments (e.g. IT serves
   HR): allocate the servicing pool first, step down, don't allocate a pool back onto itself.

## Interpretation rules (guardrails)
- Real numbers only from the data; never invent a driver total or a pool amount.
- **State the allocation basis explicitly** on every output ("allocated by revenue share") — an unstated
  basis is a disputed number.
- **Don't double-count:** a cost is in exactly one pool; a direct cost is never also pooled.
- One driver per pool; don't blend revenue and headcount into one rate. Split into two pools instead.
- Allocations must foot back to the pool exactly (±0 MMK) — reconcile before reporting.
- An allocation is not a controllable cost — flag it so a business isn't judged on overhead it can't manage.
- Currency = MMK; state the period and whether pools are actual or budgeted.

## Output shape
- An allocation table: pool → driver → rate → each unit's units → allocated MMK, footing to the pool.
- Fully-loaded cost + margin per company/department/product (direct + allocated).
- KPI tiles: total pool allocated, overhead as % of revenue per business, largest allocated charge.
- A one-line basis statement per pool. For a file, hand off to `excel-workbook` or `pdf-report`.

## Worked example
> **"Spread the 3.2bn MMK group overhead across our businesses."** Split into 3 pools: corporate mgmt 1.8bn
> by revenue, IT 0.8bn by transactions, group HR 0.6bn by headcount. Retail (62% of revenue, 55% of staff)
> carries 1.12bn of corporate + 0.33bn HR; F&B (thin revenue, high headcount) carries only 0.29bn corporate
> but 0.20bn HR. **Decision:** F&B's fully-loaded margin drops 2.1pts once HR is loaded by headcount — the
> right driver reveals a labour-heavy unit that a flat revenue split had hidden. Feed loaded costs to
> `product-profitability` and `pnl-consolidation`.

## Related
- `product-profitability` / `customer-profitability` — consume the allocated cost to reach net margin.
- `activity-based-costing` — when a single driver is too crude, refine pools into activities.
- `pnl-consolidation` — the consolidated P&L these allocations feed.
