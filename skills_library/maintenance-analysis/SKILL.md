---
name: maintenance-analysis
when: on_intent
description: Analyses City Holdings' facilities maintenance — planned vs reactive split, equipment downtime, and maintenance cost per site/asset — so the admin team can shift from firefighting to prevention. The facilities asset-reliability lens, in MMK.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "planned vs reactive maintenance / how much downtime / which asset
  keeps failing / maintenance cost / are we too reactive / work-order analysis / preventive ratio".
  Needs work orders (type planned/reactive), downtime hours, cost, asset/site, and period.
  Produces a planned-vs-reactive + downtime + cost view with the problem assets surfaced.
---

# maintenance-analysis

A facilities team that runs mostly reactive maintenance pays twice — emergency callout rates and the
downtime of a mall escalator or a warehouse chiller failing at peak. This skill measures the planned
vs reactive balance, the downtime it causes, and the assets that repeatedly break, so City Holdings can
move budget from firefighting into a preventive schedule that costs less and fails less.

## The method

1. **Classify work orders** — per order: type (planned/preventive vs reactive/corrective), asset, site, downtime hours, cost (MMK), period.
2. **Planned-maintenance %** — planned % = planned orders (or planned cost) / total. A mature estate targets a high planned share (commonly 70–80%); a low share signals a reactive, firefighting regime.
3. **Downtime** — total and per-asset downtime hours; for critical assets, availability = (period hours − downtime) / period hours.
4. **Cost split** — planned vs reactive cost (reactive typically carries an emergency premium); cost per site and per asset.
5. **Repeat offenders** — assets with multiple reactive orders or the most downtime — the candidates for replacement or a preventive plan.
6. **Rank** — worst planned% sites, highest-downtime and highest-cost assets first.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent a downtime figure — an order with no downtime logged is UNKNOWN, not zero.
- **State the period.** Planned% and downtime are period metrics; a one-off major failure can dominate a short window — note it.
- **Planned% is direction, not a target to game.** Deferring real reactive work to lift the ratio is worse — pair it with downtime and repeat-failure trends.
- **Reactive isn't always failure.** Some reactive work is minor/cosmetic; weight by criticality and cost, not raw order count alone.
- **Note estimates.** Emergency-premium and downtime-cost figures are often derived — label them.

## Output shape

- **Maintenance line:** planned% · total downtime (h) · reactive cost share (MMK) · worst repeat-offender asset.
- **Table:** site/asset · planned orders · reactive orders · downtime h · cost (MMK) · planned%.
- **So-what:** the asset to put on a preventive plan or replace, and the MMK case. Hand off to `dashboard-pro` for the reliability board, `excel-workbook` for the maintenance plan.

## Worked example

> **City Holdings — "Mandalay Mall" M&E, H1 2026:**
>
> Planned% = **48%** (portfolio norm ~72%) → reactive-heavy site.
> - Travelator #2: **5 reactive callouts, 96h downtime**, 22M MMK incl. emergency premiums.
> - Reactive work carried a ~40% cost premium over equivalent planned jobs.
> - **So what:** the site is firefighting and one ageing travelator drives most of it — put it on a scheduled preventive plan (or budget replacement); shifting these five callouts to planned would cut both the downtime at trading hours and the premium cost.

## Related

- `facilities-management` (skill) — M&E as a share of total site cost/sqft.
- `energy-consumption` (skill) — a failing asset often shows first as an intensity spike.
- `project-budget` (skill) — capex case when replacement beats repeat repair.
