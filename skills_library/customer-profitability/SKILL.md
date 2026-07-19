---
name: customer-profitability
when: on_intent
description: Profitability by customer, channel or outlet for City Holdings including cost-to-serve — revenue and margin minus the discounts, logistics, credit and service costs each account actually consumes. Cost/management-accounting routine for "which customers/channels/outlets make us money after cost-to-serve".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks for profit/margin by customer, channel, outlet, distributor or account,
  or about cost-to-serve, discount leakage, or unprofitable customers. Needs customer-level revenue + gross
  margin + serving costs (discounts, freight, credit terms, returns, service). All MMK. Produces a
  customer/channel P&L to net-of-serve margin, a ranking, and a cost-to-serve breakdown.
---

# customer-profitability

Two City Holdings distributors can buy the same volume yet earn very different profit — one takes deep
discounts, slow payment and frequent small drops, the other doesn't. Gross margin alone misses this. This
skill nets each customer/channel/outlet down past cost-to-serve (discounts, freight, credit, returns,
service) so account management, terms and channel mix rest on real profit, not turnover.

## The method
1. **Gross margin per customer** = revenue − COGS, per account/channel/outlet for the period.
2. **Cost-to-serve** — subtract the costs each account actually consumes: discounts/rebates, freight &
   delivery (by drops, not just volume), credit cost (days-outstanding × cost of capital), returns/wastage,
   dedicated service/merchandising. Attribute by a stated driver, not a flat %.
3. **Net-of-serve margin** = gross margin − cost-to-serve; margin % = net ÷ revenue.
4. **Rank & segment** into a 2×2: high-revenue/high-margin (protect), high-revenue/low-margin (fix terms),
   low-revenue/high-margin (grow), low-revenue/low-margin (rationalise).
5. **Discount & terms leakage:** compare list-to-net realisation and payment-days per account; a large
   account surviving only on price is a terms problem, not a growth story.

## Interpretation rules (guardrails)
- Real numbers only; never invent a freight or discount figure. Incomplete serve-cost → label it, don't zero.
- **State the cost-to-serve driver** (drops, days, returns) explicitly; don't spread serving cost by revenue
  if the real driver is delivery frequency.
- **Don't double-count** a discount already netted from revenue as also a cost-to-serve line.
- Weight channel margins by revenue; never simple-average account margin % to a channel number.
- Minimum activity before an account's margin is trustworthy (e.g. ≥ 30 transactions); thin accounts → "other".
- **PII care:** for named individual customers/outlets, aggregate and suppress any group with fewer than 5
  accounts; report at channel/segment level unless the account is a business entity. Currency = MMK.

## Output shape
- A customer/channel P&L: revenue → COGS → gross margin → cost-to-serve (by cause) → net-of-serve margin.
- A 2×2 profitability segmentation + a ranked account list (top/bottom).
- KPI tiles: net-of-serve margin %, share of accounts that are net-negative, avg cost-to-serve % of revenue.
- A terms/discount leakage table. For a file, hand off to `excel-workbook` or `pdf-report`.

## Worked example
> **"Which distributors make us money after everything?"** 84 distributors, revenue 61bn MMK, blended gross
> 22%. After cost-to-serve, 12 accounts turn net-negative — all high-frequency small-drop outlets on 60-day
> terms: freight (by drops) + credit cost erase a 19% gross. Top 15 accounts hold 71% of net profit.
> **Decision:** move the 12 to minimum-order + 30-day terms (recovers ~0.7bn MMK) rather than chasing their
> volume. Feed the freight driver to `route-to-market` and terms to `working-capital`.

## Related
- `cost-allocation` — supplies the serving-cost drivers apportioned here.
- `distributor-scorecard` / `route-to-market` — the channel/coverage view of the same accounts.
- `rfm-segmentation` / `working-capital` — behavioural segments and the credit/terms cost of serving.
