---
name: facilities-management
when: on_intent
description: Benchmarks City Holdings' facilities cost across sites — total and per-sqft, by service line (cleaning/security/utilities/M&E) — so the admin team can see which mall, store, or office runs expensive and why. The facilities/admin cost-control lens, in MMK.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "what does site X cost / cost per sqft / which building is
  expensive / facilities spend by service / benchmark our sites / where is admin cost going".
  Needs per-site cost by service line, floor area (sqft), and period. Produces a per-site cost
  benchmark (total + per-sqft + service mix) with the outlier sites surfaced.
---

# facilities-management

Two City Holdings malls of the same size can run 30% apart on facilities cost — and the gap is
invisible until spend is normalised per square foot and split by service. This skill turns raw
admin invoices into a comparable site benchmark: cost per sqft, service mix, and the outliers, so the
facilities team negotiates the right contract and questions the right building instead of trimming
across the board.

## The method

1. **Assemble site costs** — per site: cost by service line (cleaning, security, utilities, M&E/maintenance, waste, other), floor area in sqft, and period. All MMK.
2. **Normalise** — cost per sqft = total site cost / sqft, for the period. This is the core comparable; also compute annualised per-sqft if periods differ.
3. **Service mix** — each service line's % of the site's total; compare mixes to spot an anomaly (e.g. security 2× the portfolio norm).
4. **Benchmark** — rank sites by cost/sqft; compute portfolio median and each site's variance from it (%).
5. **Outliers** — flag sites > ~20% above median cost/sqft, and any single service line running well above peer sites.
6. **So-what** — attribute the gap to a service line, not just "expensive", so it's actionable.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent an area or split — a site missing sqft can't be normalised, mark it UNCOMPARABLE rather than guessing.
- **State the period and normalise it.** A quarter vs a year, or a site open only part-period, distorts per-sqft — annualise and note occupancy.
- **Per-sqft, not raw total, drives the comparison.** A big mall costing more is expected; cost/sqft is the fair benchmark.
- **Like-for-like sites.** A cold-storage warehouse and an office have different service profiles — benchmark within building type where possible, and say when the comparison crosses types.
- **Note estimates.** Allocated/shared costs (group security, common-area utilities) are apportioned — label them as allocations.

## Output shape

- **Facilities line:** portfolio cost/sqft (MMK) · most-expensive site + its % over median · biggest service outlier.
- **Benchmark table:** site · sqft · total cost · cost/sqft · variance vs median · dominant service.
- **So-what:** the one site/service to renegotiate or investigate. Hand off to `dashboard-pro` for the site benchmark board, `excel-workbook` for the cost model.

## Worked example

> **City Holdings retail sites, H1 2026:**
>
> Portfolio median = **3,100 MMK/sqft** (annualised).
> - "Yangon Central Mall" = 4,050 MMK/sqft → **+31% over median**; security = 34% of its mix vs 19% portfolio norm.
> - Warehouse and 4 stores cluster within ±8% of median.
> - **So what:** the mall's gap is almost entirely a security-contract outlier, not general inefficiency — retender security for that site rather than cutting cleaning across the estate.

## Related

- `space-utilization` (skill) — whether the expensive sqft is even being used.
- `energy-consumption` (skill) — the utilities line behind the cost/sqft.
- `maintenance-analysis` (skill) — the M&E service line's planned-vs-reactive story.
