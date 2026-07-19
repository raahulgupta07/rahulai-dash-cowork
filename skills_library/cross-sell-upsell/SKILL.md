---
name: cross-sell-upsell
when: on_intent
description: Find sales/CRM cross-sell and upsell whitespace — which accounts should buy which additional product next — using product-holding gaps and look-alike patterns, so City Holdings' distribution and trade-sales teams (Pahtama, Premium) grow existing accounts instead of only chasing new ones.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "where's the whitespace", "what should this account buy next", "cross-sell /
  upsell opportunities", "which outlets are missing which SKUs", "next best product / offer", "grow existing
  accounts". Needs: per-account product/SKU holdings (what each buys), order value & frequency (MMK), segment,
  and the product catalog with typical basket patterns. Produces: an account × product whitespace matrix, a
  ranked next-best-product per account, the expected uplift (MMK), and the offer to make.
---

# cross-sell-upsell

It's cheaper to grow an account that already buys than to win a new one. Across City Holdings' outlet and key-account base, most accounts buy only a slice of what they could — a grocery outlet stocking Pahtama noodles but not the sauces, a distributor taking one Premium category but not the adjacent one. This skill maps that whitespace, uses look-alike accounts to predict what each should logically carry next, and ranks the opportunities by expected uplift so reps walk in with the right add-on offer.

## The method
1. **Build the holdings matrix.** Account × product/category — who buys what, at what value (MMK) and frequency. Blanks are candidate whitespace.
2. **Whitespace = should-have minus has.** For each account, compare its holdings to look-alike accounts (same segment/tier/region) — products its peers carry but it doesn't are the cross-sell gaps.
3. **Upsell within held products.** Where an account already buys a category, flag under-indexed volume vs peers (buying, but below potential) and premium-tier trade-up opportunities.
4. **Rank by expected uplift.** `expected uplift = attach probability (from peer penetration) × typical incremental value (MMK)`; prioritize high-probability, high-value gaps over long-shots.
5. **Next-best-product & offer.** Per account, the top 1–3 products to pitch and the mechanism (bundle, intro discount, planogram add) — hand a clean list to the field.

## Interpretation rules (guardrails)
- Real holdings only, MMK; state the **period**; never fabricate a product an account "should" buy — base it on real peer penetration, and show the peer basis.
- **Whitespace must be relevant** — don't recommend a product the account's format can't sell (a kiosk isn't a candidate for a full modern-trade range); filter by format/segment.
- Attach probability comes from real look-alike penetration, not a guess — an opportunity no peer actually carries isn't whitespace.
- Exclude duplicate/merged accounts and already-declined offers; a repeatedly-rejected SKU isn't a fresh opportunity.
- Upsell must respect capacity/credit — don't push volume onto an account already stretched on receivables (check credit before loading).
- Rank by expected value, not gap count — 20 tiny gaps can be worth less than one big adjacent-category add.

## Output shape
- **Headline:** total whitespace value (MMK) and the single biggest account × product opportunity.
- **Table:** per account — top next-best products, attach probability, expected uplift (MMK), offer type.
- **Chart:** account×product whitespace heatmap; opportunity value by category (hand to `visualization-builder`).
- **So-what:** the ranked call list with the offer per account; at-risk win-back → `customer-churn`, coverage of the gap outlets → `outlet-coverage`, basket logic → `market-basket`, list export → `excel-workbook`.

## Worked example
> **User:** "Where's the cross-sell whitespace in our Yangon modern-trade accounts?"
>
> Total whitespace **MMK 180M** across 140 outlets. Biggest: 46 outlets buy Pahtama noodles weekly but carry **zero Pahtama sauces** — peer outlets of the same tier attach sauces 78% of the time → expected uplift **MMK 62M**. Second: 30 outlets on the standard detergent under-index on the premium tier (trade-up worth MMK 41M).
>
> **So what:** lead with the noodle→sauce attach on those 46 outlets — high peer-penetration, adjacent category, a simple planogram add and intro bundle; the premium detergent trade-up is the second wave. Check credit headroom before loading, then feed the list to the field. Route lapsed accounts to `customer-churn` instead.

## Related
- `customer-churn` (skill) — win-back offers for at-risk accounts share this whitespace logic.
- `market-basket` (skill) — supplies the product-affinity patterns behind next-best-product.
- `product-profitability` (skill) — steer cross-sell toward the higher-margin adjacencies.
