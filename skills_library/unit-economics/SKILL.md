---
name: unit-economics
when: on_intent
description: Per-unit economics for City Holdings — revenue, cost and margin for the natural unit of each business (per basket, per store, per cover, per delivery), plus LTV/CAC where a customer is acquired. Cost/management-accounting routine for "does each store/basket/delivery make money" and "what's our payback per customer".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about economics per basket/order, per store/outlet, per cover, per delivery/
  drop, per member, or about LTV, CAC, payback, or contribution per unit-of-operation. Needs revenue, variable
  and attributable fixed cost at the chosen unit (and acquisition/retention data for LTV/CAC). All MMK.
  Produces per-unit revenue → cost → margin, and LTV/CAC + payback where relevant.
---

# unit-economics

A group-level profit can be healthy while the atom it's built from loses money. This skill zooms to City
Holdings' natural unit — a supermarket basket, a store-month, an F&B cover, a distribution drop, a loyalty
member — and asks: does THIS unit make money, and if we acquire a customer, do they pay back? If the unit
economics don't work, scaling only scales the loss.

## The method
1. **Pick the unit** that decisions are made on: per basket, per store-month, per cover, per delivery, per
   member. State it — the unit defines every number below.
2. **Per-unit revenue** = total revenue ÷ units (or measured directly): average basket value, revenue/store,
   average cover spend, revenue/drop.
3. **Per-unit cost** = variable cost/unit + attributable fixed cost/unit (product, labour, delivery, rent
   share). Use `cost-allocation` for the fixed share; state the basis.
4. **Per-unit margin** = revenue − cost, and margin %. This is contribution-per-unit; positive = each one
   helps, negative = each one hurts.
5. **LTV/CAC (only where a customer is acquired/retained):** LTV = avg per-period contribution × expected
   lifetime (or contribution ÷ churn); CAC = acquisition spend ÷ customers acquired; healthy when LTV/CAC ≥ 3
   and payback (CAC ÷ per-period contribution) is a few months, not years.
6. **Scale readout:** a positive-margin unit means volume helps; negative means fix the unit before growing.

## Interpretation rules (guardrails)
- Real numbers only; never invent a basket value, a CAC or a churn rate. Assumed lifetime → label it.
- **State the unit and the cost basis** on every figure — "per basket, fixed allocated by transactions".
- Minimum unit base before a per-unit average is trustworthy (e.g. ≥ 30 stores / ≥ 100 baskets); thin → "other".
- **LTV uses contribution, not revenue** — an LTV built on revenue overstates value; discount future value if
  the horizon is long.
- Don't average per-unit margins unweighted across very different formats; segment (hyper vs convenience).
- Currency = MMK; state the period. **PII care:** member-level LTV reported in aggregate, suppress cohorts < 5.

## Output shape
- Per-unit P&L: revenue → variable → allocated fixed → margin (MMK + %), by segment/format.
- Where relevant: LTV, CAC, LTV/CAC ratio, payback months, with the churn/lifetime assumption stated.
- KPI tiles: contribution per unit, % of units net-negative, LTV/CAC, payback. Hand off to `excel-workbook`.

## Worked example
> **"Do our convenience baskets and members pay back?"** Avg basket 9,400 MMK, variable (COGS + card + bag)
> 7,050 → contribution 2,350/basket (25%); after store fixed allocated per transaction, net 640/basket —
> thin but positive. Loyalty: per-member contribution 3,900 MMK/month, churn 4%/mo → LTV ≈ 97,500; CAC (sign-up
> promo + app) 21,000 → LTV/CAC 4.6, payback 5.4 months. **Decision:** member economics are healthy — fund
> acquisition; but the 640/basket net means a footfall push beats a discount push. Feed to `contribution-margin`.

## Related
- `contribution-margin` — the variable/fixed split and break-even behind per-unit margin.
- `cost-allocation` — supplies the attributable fixed cost per unit.
- `store-comparison` / `rfm-segmentation` — per-store and per-member views this draws on.
