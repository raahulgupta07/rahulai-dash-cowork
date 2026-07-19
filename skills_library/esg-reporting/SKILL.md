---
name: esg-reporting
when: on_intent
description: Builds an ESG KPI scorecard for City Holdings — scoring environmental, social, and governance metrics against a chosen framework (GRI/SASB/TCFD) and board-approved targets, so the sustainability team sees exactly where the conglomerate stands versus its commitments.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks for an "ESG report / sustainability scorecard / how are we doing
  vs our ESG targets / GRI/SASB status / board ESG pack". Needs ESG metric rows (metric, period,
  value, unit, target, framework tag) across City Holdings business units. Produces a
  framework-aligned scorecard with per-pillar status (on-track / watch / off-track) and gaps.
---

# esg-reporting

City Holdings reports to lenders, regulators, and its board against public ESG commitments. This skill turns raw sustainability metrics into a disciplined scorecard mapped to a reporting framework — so a claim like "we cut emissions intensity 8%" is anchored to a period, a target, and a standard, not a vibe. It is the roll-up layer that the carbon, energy, water, waste, and social skills feed into.

## The method

1. **Scope the frame.** Confirm the framework (GRI / SASB / TCFD), the reporting period, and the org boundary (which subsidiaries/sites are in). State all three up front.
2. **Map each metric to a disclosure.** Tie every metric row to its framework code (e.g. GRI 305 emissions, GRI 303 water, GRI 403 safety) so the scorecard is audit-traceable.
3. **Score vs target.** For each KPI compute `attainment % = actual / target × 100` (or `target / actual` when lower-is-better, e.g. emissions). Classify: on-track ≥95%, watch 80–95%, off-track <80%.
4. **Roll up per pillar.** Aggregate E, S, and G into a pillar status = worst material KPI in that pillar (a red on a material metric can't be averaged away).
5. **Trend.** Compare each KPI to prior period → Δ% and direction, flag reversals against the target trajectory.
6. **Gap list.** Rank off-track KPIs by materiality × shortfall to produce the "what needs board attention" shortlist.

## Interpretation rules (guardrails)

- **Real numbers only.** Every KPI states its period, unit (tCO2e, kWh, m3, %, count) and the framework code. No fabricated disclosures.
- **Cite the methodology.** Name the standard and any emission/conversion factors used; flag any figure that is estimated, restated, or partial-coverage.
- **Lower-is-better metrics invert the math.** Emissions/water/waste attainment uses target/actual — never report a 120% "over-achievement" that's actually 20% worse.
- **Materiality gates the rollup.** An immaterial metric missing target is a footnote; a material one is the pillar status.
- **No coverage, no green.** If a subsidiary hasn't reported, mark the KPI partial — never infer the gap as zero.

## Output shape

- **Scorecard header:** framework · period · org boundary · overall RAG.
- **Per-pillar table:** KPI · framework code · actual · target · attainment % · Δ vs prior · status.
- **Board shortlist:** the off-track material KPIs, ranked, each with the one-line gap.
- Hand off to `pdf-report` (ESG / board report) or `deck-pro` for the board pack; `excel-workbook` for the auditable metric register.

## Worked example

> **Q2 2026, GRI, City Holdings (Retail + Property + Logistics):**
> **AMBER — 11 of 14 KPIs on-track; Scope 1+2 intensity off-track.**
> - Environmental: emissions intensity 3.1 tCO2e/MMK-bn vs target 2.6 → attainment 84% (watch); water intensity on-track; waste diversion 61% vs 65% (watch).
> - Social: TRIR 1.9 vs ≤2.0 (on-track); local sourcing 47% vs 40% (on-track).
> - **So what:** the intensity miss traces to the two new logistics depots on diesel gensets — board shortlist item #1, feeds the carbon-footprint drill-down.

## Related

- `carbon-footprint` (skill) — supplies the Scope 1/2/3 numbers behind GRI 305.
- `social-impact` (skill) — the S-pillar community/employment metrics.
- `pdf-report` / `deck-pro` (skills) — render the board-ready ESG pack.
