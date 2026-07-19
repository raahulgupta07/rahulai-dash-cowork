---
name: product-profitability
when: on_intent
description: Compute profitability by product or SKU for City Holdings — revenue minus COGS minus allocated cost to reach contribution and net margin, and rank the winners and losers. Cost/management-accounting routine for "which products actually make money" and "what's our margin by SKU".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks for profit/margin by product, SKU, category or brand — contribution margin,
  net margin, most/least profitable products, margin ranking. Needs product-level revenue + COGS (and ideally
  allocated overhead). All MMK. Produces a per-product P&L (revenue → COGS → contribution → allocated cost →
  net margin), a margin ranking, and a Pareto of profit.
---

# product-profitability

Revenue hides which products carry City Holdings and which quietly bleed it. A high-turnover SKU can be a
loss-maker once COGS and shelf/overhead costs land; a slow one can be the real earner. This skill builds a
clean per-product P&L down to net margin, so range decisions (keep, reprice, delist) rest on profit, not
sales volume.

## The method
1. **Contribution first.** Contribution = revenue − variable cost (COGS + variable selling/logistics). Do it
   per SKU; contribution keeps the light on even when net margin is thin.
2. **Net margin.** Net = contribution − allocated fixed/overhead cost (from `cost-allocation` — shelf space,
   handling, group overhead by a stated driver). Net margin % = net ÷ revenue.
3. **Rank** products by contribution MMK and by margin %; a product can rank high on one and low on the other
   — show both (high-volume/low-% vs low-volume/high-%).
4. **Pareto the profit.** Usually a few SKUs earn most of the profit while a long tail earns near zero or
   negative — surface the vital few and the delist candidates.
5. **Loss-makers:** flag negative-contribution SKUs (never recoverable at volume) separately from
   negative-net-but-positive-contribution SKUs (may still be worth stocking for footfall/basket).

## Interpretation rules (guardrails)
- Real numbers only; never invent a COGS or an allocation. Missing cost → label "cost incomplete", don't zero it.
- **Separate contribution from net margin** — deleting a positive-contribution SKU can raise total loss if its
  allocated fixed cost doesn't leave with it.
- **State the allocation basis** for every loaded cost; don't double-count a cost already in COGS.
- Weight category/brand margins by revenue; **never simple-average** SKU margin % to a group figure.
- Minimum volume before a per-unit margin is trustworthy (e.g. units ≥ 30); thin SKUs → "other".
- A negative margin from a promo period is not a structural loss — label the period. Currency = MMK.

## Output shape
- A per-product P&L table: revenue → COGS → contribution → allocated cost → net margin (MMK + %).
- A margin ranking (top/bottom) and a Pareto-of-profit chart.
- KPI tiles: blended net margin %, count of loss-making SKUs, profit concentration (top-20% share).
- A delist/reprice candidate list. For a file, hand off to `excel-workbook` or `pdf-report`.

## Worked example
> **"Which grocery SKUs actually make money?"** 1,240 SKUs, revenue 48bn MMK. Top 210 SKUs (17%) earn 88% of
> contribution; 96 SKUs are net-negative after shelf + handling allocation (by units handled). Of those, 61
> still have positive contribution (footfall staples — keep) but 35 lose at the contribution line — a
> re-priced or dropped low-turn imported line. **Decision:** delist the 35 true losers (+0.4bn MMK net),
> renegotiate cost on the 61 staples. Feed cost drivers to `margin-bridge`.

## Related
- `cost-allocation` — supplies the allocated overhead this loads onto each product.
- `contribution-margin` — the variable-vs-fixed split and break-even behind these numbers.
- `cogs-analysis` / `pareto-8020` — chase the cost effect and concentrate on the vital-few SKUs.
