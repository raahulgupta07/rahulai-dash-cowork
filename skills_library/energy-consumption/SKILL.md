---
name: energy-consumption
when: on_intent
description: Tracks City Holdings' energy use and cost across sites — kWh, MMK, and energy intensity (kWh/sqft) trend — so the facilities team can spot the sites drifting up, the seasonal spikes, and the efficiency wins. The facilities sustainability and utility-cost lens.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "energy usage / electricity cost / kWh / energy intensity / which
  site uses the most power / consumption trend / are we getting more efficient / carbon". Needs
  per-site meter reads (kWh), energy cost (MMK), floor area (sqft), and period. Produces a
  consumption + intensity trend with the rising/outlier sites surfaced.
---

# energy-consumption

Energy is one of City Holdings' largest and most controllable facilities costs, but a raw kWh total
hides everything — a bigger mall should use more power. This skill normalises to energy intensity
(kWh per sqft) and trends it over time, so the facilities team separates "large" from "inefficient",
catches the site whose intensity is creeping up (a failing chiller, a stuck-on system), and proves
whether efficiency projects actually landed.

## The method

1. **Assemble meter data** — per site per period: consumption (kWh), energy cost (MMK), floor area (sqft), and where available a weather/degree-day or trading-hours normaliser.
2. **Energy intensity** — intensity = kWh / sqft for the period. This is the core comparable across differently sized sites.
3. **Unit cost** — MMK per kWh = cost / kWh; separates a tariff/price change from a real consumption change.
4. **Trend** — plot intensity per site over periods; compute period-on-period and year-on-year % change; flag sustained upward drift.
5. **Benchmark** — rank sites by intensity; portfolio median and each site's variance; account for site type (cold storage » office).
6. **Attribute** — is a rise volume (more kWh), price (higher MMK/kWh), or seasonal (cooling load)? Say which before recommending.

## Interpretation rules (guardrails)

- **Real numbers only, MMK and kWh.** Don't invent a meter read — an estimated/gap-filled bill is flagged as estimated, not treated as actual.
- **State the period and normalise it.** Compare like periods; a hot quarter or longer month lifts kWh — use intensity and note the season.
- **Separate price from volume.** Rising cost with flat kWh is a tariff story, not an efficiency one — always split MMK/kWh from kWh.
- **Intensity, not raw kWh, ranks sites.** And only within building type — cold-chain intensity dwarfs office and isn't a fault.
- **Note estimates.** Weather-normalisation and carbon factors are assumptions; label derived figures.

## Output shape

- **Energy line:** portfolio intensity (kWh/sqft) · YoY change % · highest-intensity site · fastest-rising site.
- **Trend table/chart:** site · kWh · MMK · intensity · Δ vs prior period · MMK/kWh.
- **So-what:** the site to audit and whether it's volume/price/season. Hand off to `dashboard-pro` for the intensity trend board, `excel-workbook` for the utility model.

## Worked example

> **City Holdings sites, kWh/sqft, FY26 quarterly:**
>
> - "Yangon Central Mall" intensity up **Q1 18 → Q2 23 kWh/sqft (+28%)** while MMK/kWh held flat → a volume, not price, rise.
> - Portfolio median intensity broadly stable QoQ.
> - **So what:** the mall's jump is real consumption in a cooling quarter but 28% exceeds normal seasonal lift — dispatch an HVAC audit for a failing chiller or stuck controls before Q3 peak cooling compounds the cost.

## Related

- `facilities-management` (skill) — utilities as a share of total site cost/sqft.
- `maintenance-analysis` (skill) — the failing asset behind an intensity spike.
- `space-utilization` (skill) — empty floors still consuming HVAC/lighting.
