---
name: rent-roll
when: on_intent
description: Rent-roll analysis for City Properties / City Ventures — tenant list, contracted rent, arrears, escalations, and income by tenant or category. The billing-and-collection truth behind a City Holdings retail asset.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks who the tenants are, contracted vs collected rent, arrears/overdue,
  rent escalations, or income by tenant/category/anchor-vs-inline. Data needed: a lease/tenancy
  table (tenant, unit, asset, contracted rent, start/end, escalation %) + a billing/receipts ledger.
  Output: ranked income contribution, arrears aging, and escalation upside.
---

# rent-roll

The rent roll is the income spine of every City Properties / City Ventures asset — who pays, how
much, whether they've paid, and how the rent steps up over the term. This skill reads the tenancy
schedule and the receipts ledger together to answer the leasing team's real questions: which tenants
carry the asset, who is falling into arrears, and how much contracted escalation is already banked
but not yet billed.

## The method

1. **Income by tenant + category.** Sum annual contracted rent per tenant; roll up by category
   (anchor / F&B / fashion / services) and by asset. `tenant_share_% = tenant_rent / asset_rent`.
   Flag concentration — any single tenant > ~15% of an asset's income is a risk line.
2. **Contracted vs collected.** Join receipts to billings: `collection_% = collected / billed × 100`.
   The gap is the arrears exposure, not a rounding note.
3. **Arrears aging.** Bucket overdue balances 0–30 / 31–60 / 61–90 / 90+ days by tenant. The 90+
   bucket is the write-off/legal candidate; surface it by name and MMK.
4. **Escalations.** For each active lease, apply the contracted step (`next_rent =
   current_rent × (1 + escalation_%)`) at its review date → banked uplift over the next 12 months
   the roll should already reflect. Flag leases past their review date not yet stepped (lost income).
5. **Rank + attribute.** Order tenants by income and by arrears; the leasing view is "top payers"
   and "top debtors" side by side.

## Interpretation rules (guardrails)

- **Real numbers only.** Never model an escalation that isn't in the lease, and never assume a
  payment to close a collection gap — an unmatched receipt is arrears until proven.
- **Annualise + state basis.** Monthly rents → ×12 before contribution %; mixed bases distort shares.
- **Aging is as-of a date.** Arrears buckets move daily — always print the as-of date.
- **Part-period leases.** A tenant who started mid-year contributes pro-rata to actual income but
  full contracted rent forward — don't conflate the two; label which you're showing.
- **NULL tenant / holdover.** A blank tenant on a billed unit is a data gap, not a payer — exclude
  from "top tenant", flag for cleanup.

## Output shape

- **KPIs:** total contracted rent (MMK/yr), collection %, total arrears + 90+ balance, banked
  escalation upside next 12m.
- **Tables:** income by category · top-10 tenants by income · arrears aging by tenant.
- **So-what:** the debtor to chase and the un-stepped lease to bill, each in MMK.
- Hand off to `excel-workbook` for the full roll, `dashboard-pro` for the income/arrears view.

## Worked example

> **City Mall Yankin — rent roll, as-of 30 Jun.**
> Contracted rent MMK 3.02bn/yr across 74 tenants; anchor supermarket = **19% of income**
> (concentration flag). Collection 94.1% → **MMK 178m arrears**, of which **MMK 61m is 90+ days**
> (3 F&B tenants). Six leases passed their April review un-stepped = **MMK 44m/yr banked uplift not
> billed**. **Decision:** issue the six escalation notices now (recovers MMK 44m at zero cost) and
> move the MMK 61m 90+ block to formal demand before it ages further.

## Related

- `occupancy-yield` (skill) — the asset-level roll-up this feeds.
- `lease-expiry` (skill) — the same leases viewed by end date / renewal risk.
- `excel-workbook` (skill) — exports the full tenant-by-tenant roll.
