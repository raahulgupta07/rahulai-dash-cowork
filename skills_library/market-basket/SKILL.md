---
name: market-basket
when: on_intent
description: Basket/affinity analysis for retail — which products sell together in the same City Mart / Ocean transaction, scored by support/confidence/lift, to surface cross-sell and bundle opportunities. Pick it for "what sells with X", "product affinity", "bundle ideas", "cross-sell".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks which products are bought together, for cross-sell/bundle/
  planogram ideas, or "customers who buy X also buy Y". Needs POS basket lines (transaction_id,
  sku/product, optional qty/store/date). Produces ranked item pairs with support, confidence,
  lift, and a merchandising recommendation.
---

# market-basket

Every checkout at City Mart, Ocean, Marketplace or City Express is a basket of items bought together. Mining those baskets reveals which SKUs travel as a pair — the raw material for cross-sell prompts, bundle promos, planogram adjacencies and combo pricing. For a large grocer running thousands of SKUs, a lift of 3× on two everyday items is money left on the shelf.

## The method
1. **Define the basket unit.** One basket = one `transaction_id` (a single till receipt). If the source is line-level POS, `GROUP BY transaction_id` and collect the distinct set of `product`/`sku` per basket. Decide the item grain up front — SKU, or category/brand for a broader read.
2. **Count occurrences.** Total baskets `N`. Per item, `baskets_with(A)`. Per candidate pair, `baskets_with(A AND B)` via a self-join of the basket-item table on `transaction_id` with `a.sku < b.sku` (avoids dup/mirror pairs and self-pairs).
3. **Compute the three metrics** for every pair:
   - support = `baskets_with(A&B) / N` (how common the combo is)
   - confidence(A→B) = `baskets_with(A&B) / baskets_with(A)` (of A-buyers, share who also buy B)
   - lift = `support(A&B) / (support(A) * support(B))` — >1 = bought together more than chance, <1 = substitutes.
4. **Filter for signal.** Keep pairs with a minimum absolute co-occurrence (n>=30 baskets, not just a support %) AND lift > 1. Rare pairs with huge lift on 3 baskets are noise.
5. **Rank** by lift (strength of association), then by support (reach). Report confidence in BOTH directions — A→B and B→A are different decisions (which item anchors the promo).

## Interpretation rules (guardrails)
- **Real transactions only.** Exclude returns/voids/refund lines, NULL/blank SKU lines, and non-merchandise lines (bags, deposits, rounding) before counting — they inflate false pairs.
- **Lift is the truth metric, not confidence alone.** High confidence can just mean B is a bestseller everyone buys (milk, rice). Lift divides that out: lift = P(A&B)/(P(A)·P(B)).
- **Direction matters.** confidence(A→B) ≠ confidence(B→A). State which you're using and why (anchor the promo on the item the shopper decides on first).
- **Minimum sample.** Never surface a pair backed by <30 baskets; state the period and store scope so the number is reproducible.
- **Substitutes vs complements.** lift < 1 = the two are alternatives (rarely in the same basket) — useful for range rationalisation, not bundling.

## Output shape
- **Top pairs table:** item A · item B · co-baskets(n) · support% · confidence A→B · confidence B→A · lift.
- **KPIs:** baskets analysed (N), period, store scope, count of pairs with lift>2.
- **So-what:** 3-5 concrete cross-sell/bundle actions. Hand off to `dashboard-pro` for an interactive affinity view, or `excel-workbook` / `pdf-report` for a buyer-ready file.

## Worked example
> **Ocean hypermarket, Yangon, last 90 days, 412,000 baskets.**
> Top pair: **instant coffee 3-in-1 sachets ↔ sweetened condensed milk** — co-baskets 9,140, support 2.2%, confidence(coffee→milk) 31%, lift **3.4**. Also **cooking oil ↔ rice (5kg)** lift 2.1, and **baby diapers ↔ wet wipes** lift 4.7.
> **Decision:** end-cap the coffee sachets beside condensed milk and run a "coffee corner" combo at a 5% basket discount; move wet wipes to the diaper aisle. The diaper↔wipes lift of 4.7 on ~6k baskets is the highest-confidence, lowest-risk bundle to trial first.

## Related
- `pareto-8020` — which SKUs drive the volume that these baskets are built from.
- `promo-effectiveness` — measure the uplift once a bundle goes live.
- `sku-velocity-abc` — confirm both bundle items are healthy movers before promoting.
