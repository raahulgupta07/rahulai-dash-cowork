---
name: spend-analysis
when: on_intent
description: Analyse City Holdings' procurement spend — total addressable spend sliced by category, supplier and company, with concentration, tail spend and maverick-buying views. Pick this for "where does our money go", "spend by category/supplier", "who are our biggest vendors", or "how fragmented is our tail spend".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks how procurement spend breaks down by category, supplier or company, or
  about supplier concentration, tail spend, or off-contract buying. Needs PO/invoice lines with amount,
  supplier, category and company. Produces a spend cube (category × supplier × company), concentration
  metrics and a tail-spend view — the base map for savings and vendor rationalisation.
---

# spend-analysis

You can't negotiate or save on spend you can't see. Across City Holdings' companies the same category
(packaging, logistics, IT, facilities) is often bought from dozens of suppliers at different prices —
fragmentation that costs leverage. Spend analysis makes the money visible by category and supplier so
the group can consolidate volume, cut the long tail, and target the biggest pools for savings.

## The method
1. **Define addressable spend.** Sum invoice/PO line amounts in the period; classify taxes, intercompany
   and pass-through separately — say what's in scope.
2. **Slice the cube:** spend by category, by supplier, by company, and the crossings (e.g. packaging ×
   supplier × company) so a category can be seen consolidated across the group.
3. **Concentration:** rank suppliers by spend; compute the Pareto — what % of suppliers make 80% of
   spend (hand to `pareto-8020`) — plus a simple top-N share. High concentration = leverage or risk.
4. **Tail spend:** suppliers/transactions below a threshold (e.g. bottom 20% of spend) — the many small
   vendors that cost more to manage than they're worth; size the tail and its supplier count.
5. **Maverick / off-contract (if flags available):** spend outside preferred suppliers or without a PO —
   a leakage FINDING.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period and the spend scope (what's excluded).
- **Normalise supplier names** before ranking — "Pahtama", "Pahtama Group", "Pahtama Co Ltd" are one
  vendor; un-merged names understate concentration.
- Distinguish **spend from savings** — this maps where money goes; the delta vs target is `procurement-savings`.
- A single big supplier isn't automatically bad — flag concentration as a **risk/leverage FINDING** for
  review, not a verdict.
- Categorise consistently; uncategorised spend must show as its own "unclassified" bucket, never dropped
  or forced into a ranking winner.
- Exclude intercompany trading or group spend is double-counted; note it.

## Output shape
- **KPIs:** total addressable spend, # suppliers, top-10 supplier share %, category count, tail spend %.
- **Spend cube:** category × supplier × company tables, sorted by MMK.
- **Concentration:** Pareto curve + top-N share; **Tail:** count and MMK of sub-threshold suppliers.
- **Findings:** consolidation candidates + any maverick/off-contract leakage.
- Hand off to `excel-workbook` (spend cube) / `dashboard-pro` / `procurement-savings`.

## Worked example
> **"Where does packaging spend go across the group?"** Packaging = 6.4bn MMK/yr across 41 suppliers;
> top 5 make 62%, but the tail is **31 suppliers sharing 640M MMK** — high management cost, no leverage.
> City Mart and City F&B both buy corrugated boxes from different vendors at a ~9% price gap.
> **Finding + action:** consolidate corrugated to one group contract (est. 240M MMK savings pipeline →
> `procurement-savings`) and rationalise the 31-supplier tail.

## Related
- `procurement-savings` — turn the spend map into negotiated and realised savings.
- `pareto-8020` — the 80/20 concentration computation.
- `vendor-payment-terms` — layer terms onto the top suppliers this surfaces.
