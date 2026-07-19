---
name: license-compliance
when: on_intent
description: Software license compliance analysis for City Holdings corporate IT — entitlement vs deployed, over/under-licensing, true-up and audit risk, and spend by vendor across ERP, cloud, and desktop software. Shows exposure before a vendor audit finds it.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about software licensing, entitlement vs usage, over- or under-licensing, true-up
  cost, audit exposure, or license spend by vendor. Data needed: entitlements (product, vendor, licenses owned,
  metric per-user/per-device/per-core, cost) and deployments (installs/active users/devices per product). Output:
  compliance position per product (surplus/shortfall), true-up risk in MMK, and reclaimable waste.
---

# license-compliance

City Holdings pays for software across ERP, cloud, and thousands of desktops — and pays twice if it's under a
vendor audit with a shortfall, or overpays for licenses nobody uses. This skill reconciles what's entitled against
what's actually deployed to show the true compliance position per product, the true-up exposure a vendor audit
would surface, and the licenses that can be reclaimed — so the renewal is right-sized before money is spent or a
penalty is charged.

## The method

1. **Entitlement vs deployed.** For each product, compare `licenses_owned` to `deployed` on the SAME metric
   (per-user, per-device, or per-core — mixing metrics is the classic error). `position = owned − deployed`.
2. **Shortfall = audit risk.** A negative position (deployed > owned) is unlicensed use. `true_up_risk =
   shortfall × unit_cost` — the MMK a vendor could bill at audit, often at list (not discounted) price.
3. **Surplus = reclaimable waste.** A positive position with low active usage is spend to cut at renewal.
   Distinguish owned-but-uninstalled from installed-but-inactive (last-used data) — both are recoverable.
4. **By vendor.** Roll product positions up to vendor level; audit risk clusters by vendor (the ones with active
   audit programmes matter most). Rank by MMK exposure.
5. **Rank + attribute.** Name the products with the largest shortfall (buy/remediate) and the largest idle surplus
   (reclaim/renegotiate); that pair is the true-up action list.

## Interpretation rules (guardrails)

- **Real numbers only.** Never estimate a deployment count to close the reconciliation; a product with no reliable
  install data is "unmeasured", reported separately — don't guess it into compliance or breach.
- **Match the license metric exactly.** Per-user ≠ per-device ≠ per-core; a position computed across mismatched
  metrics is wrong — state the metric per product.
- **State the period + price basis.** True-up risk depends on list vs contract price and the count date — state
  both so the MMK figure is defensible.
- **Cost in MMK.** Size both shortfall risk and reclaimable surplus in MMK; that's the decision.
- **Findings, not blame.** Attribute to products and vendors, not to teams that installed. A NULL product/metric
  never ranks — flag the data gap.

## Output shape

- **KPIs:** products in shortfall, total true-up risk (MMK), reclaimable surplus (MMK), vendors at risk.
- **Tables:** position by product (owned/deployed/gap) · true-up risk by vendor · idle-surplus by product.
- **So-what:** the product to remediate before audit, the surplus to reclaim at renewal, and the MMK of each.
- Hand off to `dashboard-pro` for the exposure view, `excel-workbook` for the per-product reconciliation.

## Worked example

> **Corporate IT — license position, annual review.**
> Across 34 products, **6 are in shortfall** with a combined true-up exposure of **MMK 214M** (concentrated in one
> ERP module deployed to 40 more users than owned — the highest audit risk). Separately, **310 desktop suites are
> owned but unused 6+ months** (~MMK 96M reclaimable at renewal). **Decision:** remediate the ERP shortfall now
> (before the vendor's audit cycle) and drop the idle desktop seats at the next true-up — closes the largest
> exposure and funds part of it from reclaimed waste.

## Related

- `asset-inventory` (skill) — the devices these per-device licenses attach to.
- `cloud-cost` (skill) — SaaS/cloud subscriptions that overlap with licensing.
- `it-project-portfolio` (skill) — renewal and remediation projects.
