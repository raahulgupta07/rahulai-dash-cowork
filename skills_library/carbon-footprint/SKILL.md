---
name: carbon-footprint
when: on_intent
description: Computes City Holdings' greenhouse-gas footprint across Scope 1, 2, and 3 with emissions intensity and trend — the core ESG/sustainability carbon-accounting skill that turns fuel, electricity, and supply-chain activity data into audit-ready tCO2e.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "carbon / CO2 / emissions / our footprint / Scope 1/2/3 /
  emissions intensity / are we decarbonising". Needs activity data (fuel litres, kWh purchased,
  business travel, purchased goods) with emission factors, per site/period. Produces
  Scope-split tCO2e, intensity ratios, and a reduction trajectory.
---

# carbon-footprint

City Holdings' carbon number drives its lender covenants, its net-zero pledge, and the GRI 305 disclosure. This skill converts operational activity — diesel burned in logistics trucks, grid electricity in malls, purchased goods — into tonnes of CO2-equivalent, split by the GHG Protocol's three scopes, so decarbonisation is measured, not asserted.

## The method

1. **Classify each source into a Scope.** Scope 1 = owned combustion (fleet fuel, gensets, gas). Scope 2 = purchased electricity/heat. Scope 3 = value chain (purchased goods, logistics, business travel, waste). State which scopes are in the boundary.
2. **Apply emission factors.** `tCO2e = activity × factor`. Fuel litres × fuel factor; kWh × grid factor (use the Myanmar grid factor, cite the source/year); Scope 3 via spend- or activity-based factors. Always name the factor set (IPCC / IEA / DEFRA / national).
3. **Sum per scope and total.** Roll up by site → business unit → group, keeping the scope split intact.
4. **Intensity.** `emissions intensity = total tCO2e / activity denominator` — per revenue (tCO2e/MMK-bn), per m2 (property), or per tonne-km (logistics). Intensity, not absolute, is comparable across a growing business.
5. **Trend & trajectory.** Δ% vs prior period and vs the net-zero glidepath; flag whether the reduction rate is on pace.
6. **Hotspots.** Rank sites/sources by contribution → the 20% of sources driving 80% of emissions.

## Interpretation rules (guardrails)

- **Real numbers only, in tCO2e.** State the period, the scopes covered, and the org boundary. No invented tonnage.
- **Cite every factor.** Name the emission-factor source and vintage; a footprint is only as credible as its factors. Flag any spend-based Scope 3 as an estimate.
- **Market vs location-based Scope 2.** If renewable certificates exist, report both; never silently pick the flattering one.
- **Don't compare absolute across different boundaries.** A new subsidiary inflates absolute tonnes — lead with intensity.
- **Scope 3 is usually the biggest and the least certain.** Label its coverage and method; incomplete Scope 3 is partial, not zero.

## Output shape

- **Headline:** total tCO2e · scope split (S1/S2/S3) · intensity · Δ vs prior · period.
- **Table:** site/unit · Scope 1 · Scope 2 · Scope 3 · total · intensity.
- **Hotspot chart:** top emitting sources ranked, with the factor cited.
- Hand off to `esg-reporting` (feeds GRI 305), `energy-efficiency` (Scope 2 drill-down), `pdf-report`/`deck-pro` for the carbon section.

## Worked example

> **FY2026, GHG Protocol, City Holdings group (S1+S2, partial S3):**
> **Total 48,200 tCO2e — S1 12,400 / S2 29,900 / S3 5,900 (partial); intensity 3.1 tCO2e/MMK-bn, +6% YoY.**
> - Hotspot: the logistics fleet (Scope 1 diesel) = 9,800 tCO2e, 20% of the total; the two new depots' gensets added 1,400 tCO2e.
> - Grid factor 0.52 tCO2e/MWh (IEA Myanmar 2025, location-based). Scope 3 = purchased goods only, spend-based (estimate).
> - **Decision:** intensity rose because output grew faster than efficiency — prioritise fleet electrification + genset-to-grid at the new depots.

## Related

- `energy-efficiency` (skill) — the kWh behind Scope 2 and the reduction levers.
- `esg-reporting` (skill) — carbon rolls into the GRI 305 disclosure.
- `energy-consumption` / `deck-pro` (skills) — supporting energy data and the board carbon slide.
