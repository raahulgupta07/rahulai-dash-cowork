---
name: cloud-cost
when: on_intent
description: Cloud cost analysis for City Holdings corporate IT — spend by service/account/environment, cost trend and drivers, and waste/optimization opportunities across the cloud estate. Shows where the cloud bill goes and what can be cut without touching production.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about cloud spend, cost by service or account, cost trend/drivers, budget overrun,
  or savings/waste/optimization. Data needed: a cloud billing export (period, service, account/subscription,
  environment, resource, cost, usage/utilization where available) and a budget where one exists. Output: spend by
  service/account, trend and top drivers, and ranked optimization opportunities in MMK.
---

# cloud-cost

City Holdings' cloud bill grows quietly — an oversized ERP database, forgotten non-production environments, idle
resources nobody turned off. This skill reads the billing export to show where the money actually goes, what's
driving the trend, and where spend can be cut WITHOUT touching production — so the cloud budget is controlled by
removing waste, not by starving the systems that run the business.

## The method

1. **Spend by dimension.** Total cost split by service, then account/subscription, then environment
   (prod/non-prod). Concentration is normal — a few services carry most of the bill; find them first.
2. **Trend + drivers.** Period-over-period change per service; decompose the delta into the services that MOVED
   it. A rising bill is only actionable when you know which service caused it, not just that it rose.
3. **Waste detection.** Flag idle/under-utilized resources (low CPU/IO on compute, unattached storage, orphaned
   IPs), non-prod running out-of-hours, and un-right-sized instances. Each is spend with no production impact to
   remove.
4. **Commitment coverage.** Where reserved/committed-use discounts apply, compare on-demand spend to commitment
   coverage — uncommitted steady-state usage is discountable waste.
5. **Rank + attribute.** Order opportunities by MMK saving × confidence (idle = high confidence; right-sizing =
   needs validation). Name the top few and their owning account.

## Interpretation rules (guardrails)

- **Real numbers only.** Size a saving only from actual utilization/billing data; never assume a resource is idle
  without usage evidence — label "unverified" opportunities separately from confirmed ones.
- **State the period + currency.** Cloud spend is period-bound and often billed in USD — state the period and the
  conversion basis, and report savings in MMK for the decision-maker.
- **Prod is off-limits to guesswork.** Only recommend cuts on non-prod or evidenced-idle resources; never propose
  downsizing a production system without a utilization case.
- **Trend needs decomposition.** "Bill up 18%" is not a finding until attributed to the services that moved it.
- **Findings, not blame.** Attribute to services and accounts, never to teams. A NULL service/account never ranks
  — flag the tagging gap (untagged spend is itself a finding).

## Output shape

- **KPIs:** total spend (MMK), MoM change %, waste identified (MMK), top-3 service concentration %.
- **Tables:** spend by service · trend drivers (delta decomposition) · optimization opportunities ranked by MMK.
- **So-what:** the top savings to action (with confidence), and the MMK/month they return.
- Hand off to `dashboard-pro` for the spend + trend view, `excel-workbook` for the resource-level line-list.

## Worked example

> **Corporate IT — cloud cost, monthly.**
> Total spend **MMK 640M**, up 18% MoM. Decomposition: 70% of the increase is one oversized ERP-reporting database
> and a non-production analytics environment left running 24×7. Waste scan: **MMK 88M/month** in confirmed idle —
> the out-of-hours non-prod (high confidence) plus unattached storage. Steady-state compute is 80% on-demand
> (discountable). **Decision:** schedule non-prod to business hours and right-size the ERP-reporting DB (validated
> against its utilization), then apply committed-use discounts to steady compute — cuts ~MMK 88M/month now with no
> production impact, more once commitments land.

## Related

- `capacity-planning` (skill) — the utilization behind right-sizing decisions.
- `license-compliance` (skill) — SaaS subscriptions adjacent to cloud spend.
- `it-project-portfolio` (skill) — the optimization initiatives this feeds.
