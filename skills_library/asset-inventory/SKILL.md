---
name: asset-inventory
when: on_intent
description: IT asset lifecycle analysis for City Holdings corporate IT — asset counts by type/site/status, age and refresh backlog, warranty/EOL exposure, and utilization across stores, warehouses, and offices. Shows what's owned, aging, and idle.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about the IT asset estate, hardware age, refresh/replacement backlog, warranty or
  end-of-life exposure, or under-used assets. Data needed: an asset register (asset id, type, site, purchase/
  in-service date, warranty/EOL date, status active/spare/retired, assigned user, last-seen/utilization). Output:
  counts by type and site, age and refresh backlog, EOL exposure, and idle/under-utilized assets.
---

# asset-inventory

City Holdings runs thousands of IT assets — POS terminals and scanners in stores, servers and network gear in
warehouses, laptops in offices. Aging hardware fails during trading, out-of-warranty kit costs more to fix, and
idle assets tie up capital. This skill reads the asset register to show what's owned, what's due for refresh, what
carries EOL risk, and what's sitting idle — so the refresh budget targets the assets that actually need it.

## The method

1. **Estate profile.** Count assets by type and site, split by status (active / spare / in-repair / retired). The
   baseline of what exists and where.
2. **Age + refresh backlog.** `age = today − in_service_date`; bucket against the refresh policy (e.g. POS 5y,
   laptops 4y). Count assets PAST refresh age = the backlog; express as a % of the fleet per type.
3. **Warranty / EOL exposure.** Count assets past warranty and past vendor end-of-life/end-of-support, by site.
   Out-of-support assets are the risk register — a failure has no vendor fix path.
4. **Utilization.** Where usage data exists (last-seen, login/transaction counts), flag assets active-but-idle
   (assigned, not used) and spares — capital recoverable by redeployment.
5. **Rank + attribute.** Name the sites/types with the worst refresh backlog AND highest EOL exposure; that pair
   is the refresh priority list.

## Interpretation rules (guardrails)

- **Real numbers only.** Don't infer an in-service date to compute age; an asset with no date is "unknown age",
  excluded from the age profile with the exclusion stated — never guess it into the backlog.
- **Utilization needs evidence.** Only call an asset idle with actual last-seen/usage data; absence of a signal
  isn't proof of idleness — label "unknown utilization" separately.
- **State the period + policy.** Refresh backlog depends entirely on the refresh-age policy per type — state it so
  the number is reproducible.
- **Cost in MMK.** Where replacement cost is known, size the refresh backlog and idle-capital in MMK — that frames
  the decision.
- **Findings, not blame.** Attribute to sites and asset types, never to the assigned individual. A NULL site/type
  never ranks — flag the register gap.

## Output shape

- **KPIs:** total active assets, % past refresh age, out-of-support count, idle/spare count, refresh cost (MMK).
- **Tables:** counts by type × site · refresh backlog by type · EOL/warranty exposure by site · idle assets.
- **So-what:** the site × type to refresh first, and the risk/capital it addresses.
- Hand off to `dashboard-pro` for the estate + age view, `excel-workbook` for the refresh line-list.

## Worked example

> **Corporate IT — asset estate, Q2.**
> 6,180 active assets; **22%** of store POS terminals are past their 5-year refresh age, concentrated in the
> Mandalay region, and **140 units are out of vendor support** (no fix path if they fail during trading). 210
> laptops are assigned but unused 90+ days (~MMK 168M recoverable capital). **Decision:** prioritize the Mandalay
> POS refresh (worst backlog + on out-of-support hardware) and reclaim the idle laptops into the spares pool —
> removes the highest trading-risk exposure and frees capital before the next buy.

## Related

- `license-compliance` (skill) — the software entitlements riding on these assets.
- `capacity-planning` (skill) — server/network headroom on the estate.
- `it-project-portfolio` (skill) — the refresh programmes these findings feed.
