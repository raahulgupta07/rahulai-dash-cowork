---
name: energy-efficiency
when: on_intent
description: Measures City Holdings' energy efficiency — energy consumed per unit of output, per site, and the reduction achieved versus baseline — the ESG/sustainability skill that turns kWh meter data into intensity KPIs and identifies where energy is being wasted.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "energy efficiency / energy intensity / kWh per store /
  are we using less energy / energy reduction vs baseline / which site wastes energy". Needs
  metered energy (kWh) plus an output denominator (sales, m2, tonnes, headcount) per site/period.
  Produces energy-intensity KPIs, a site leaderboard, and reduction-vs-baseline.
---

# energy-efficiency

Energy is one of City Holdings' largest controllable operating costs and its Scope 2 carbon driver. This skill normalises raw kWh into an intensity KPI — energy per unit of business output — so a mall that grew sales isn't unfairly flagged for using more energy, and a genuinely wasteful site can't hide behind absolute totals. It is the operational efficiency lens beneath the carbon number.

## The method

1. **Fix the denominator.** Pick the output basis per business type: retail = kWh/m2 or kWh/MMK-sales; property = kWh/m2; logistics = kWh/tonne-km. State it — intensity is meaningless without it.
2. **Compute intensity.** `energy intensity = total kWh / output`. Do it per site and per period on the same basis.
3. **Baseline the reduction.** `reduction % = (baseline intensity − current intensity) / baseline intensity × 100`. Name the baseline year explicitly.
4. **Rank sites.** Build a leaderboard of intensity best→worst; the gap between median and worst = the recoverable savings.
5. **Weather/occupancy normalise where it matters.** If comparing across seasons, note cooling-degree-days or occupancy so a hot-season spike isn't misread as waste.
6. **Estimate the prize.** For the worst sites, `savings = (site intensity − target intensity) × output` → kWh and cost recoverable.

## Interpretation rules (guardrails)

- **Real numbers only, in kWh.** State the period, the denominator, and the baseline year. No invented meter reads.
- **Never rank on absolute kWh.** A bigger site uses more energy by design — always rank on intensity.
- **Cite the baseline and any normalisation.** A "12% reduction" must name its baseline year and whether it's weather-adjusted; flag estimated meter data.
- **Exclude incomplete meters from the denominator.** A site with a missing month is partial coverage, not a low-energy hero.
- **Efficiency ≠ absolute reduction.** Intensity can improve while total kWh rises (growth) — report both and say which the target tracks.

## Output shape

- **Headline:** group energy intensity · reduction vs baseline · total kWh · period.
- **Site leaderboard:** site · kWh · output · intensity · vs median · rank.
- **Savings shortlist:** worst sites, recoverable kWh + cost to close the gap to target.
- Hand off to `carbon-footprint` (Scope 2 conversion), `esg-reporting` (GRI 302), `excel-workbook` for the site register, `deck-pro` for the efficiency slide.

## Worked example

> **H1 2026, City Holdings retail (28 stores), baseline 2024:**
> **Group intensity 142 kWh/m2 — down 9% vs baseline; but 4 stores drag.**
> - Best quartile ~95 kWh/m2; worst store (Mandalay-3) 231 kWh/m2 = 63% above median, old chillers.
> - Closing the bottom 4 stores to median = ~410 MWh/yr and ~2,100 tCO2e recoverable.
> - **Decision:** the reduction target is being met on average, but the chiller retrofit at 4 stores is the concentrated win — fund it and re-baseline.

## Related

- `carbon-footprint` (skill) — kWh × grid factor = the Scope 2 tonnes.
- `energy-consumption` (skill) — the raw consumption feed this normalises.
- `esg-reporting` (skill) — energy intensity is the GRI 302 disclosure.
