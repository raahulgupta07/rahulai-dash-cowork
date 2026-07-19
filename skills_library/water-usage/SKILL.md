---
name: water-usage
when: on_intent
description: Measures City Holdings' water consumption, water intensity per unit of output, and reduction versus baseline by site — the ESG/sustainability skill that turns meter readings into water KPIs against the group's efficiency and stewardship targets.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "water / water consumption / water intensity / are we using
  less water / water per store / water reduction / stewardship". Needs metered water volume (m3)
  plus an output denominator (m2, sales, headcount) per site/period. Produces consumption totals,
  water intensity, reduction-vs-baseline, and a site leaderboard.
---

# water-usage

Water is a rising material issue for City Holdings, especially in water-stressed Myanmar dry-zone sites. This skill normalises metered consumption into an intensity KPI — cubic metres per unit of output — so growth doesn't masquerade as waste, and reports reduction against a stated baseline for the GRI 303 disclosure and the group stewardship target.

## The method

1. **Fix the denominator.** Retail = m3/m2 or m3/MMK-sales; property = m3/m2 or m3/occupant; state it explicitly.
2. **Compute intensity.** `water intensity = total m3 / output`, per site and per period on one basis.
3. **Reduction vs baseline.** `reduction % = (baseline intensity − current intensity) / baseline intensity × 100`. Name the baseline year.
4. **Rank sites.** Intensity leaderboard best→worst; the median-to-worst gap = recoverable volume.
5. **Flag stressed sites.** Tag sites in water-stressed basins — a moderate intensity there matters more than a high one where water is abundant.
6. **Estimate recoverable volume.** For worst sites, `savings = (site intensity − target) × output` → m3 recoverable, and any reuse/recycling share.

## Interpretation rules (guardrails)

- **Real numbers only, in m3.** State the period, the denominator, and the baseline year. No invented meter reads.
- **Never rank on absolute m3.** A larger or busier site consumes more by design — rank on intensity.
- **Cite the baseline and source.** A "reduction" must name its baseline year; flag estimated or interpolated meter data.
- **Water stress weights the priority.** Note which sites are in stressed basins; equal intensity ≠ equal risk.
- **Incomplete meters are partial coverage.** Don't infer a missing site's usage as zero.

## Output shape

- **Headline:** group water intensity · reduction vs baseline · total m3 · period.
- **Site leaderboard:** site · m3 · output · intensity · stress flag · rank.
- **Savings shortlist:** worst sites, recoverable m3 to reach target.
- Hand off to `esg-reporting` (GRI 303), `excel-workbook` for the water register, `deck-pro`/`pdf-report` for the stewardship section.

## Worked example

> **H1 2026, City Holdings property (9 buildings), baseline 2024:**
> **Group intensity 1.4 m3/m2 — down 6% vs baseline; one stressed site is the risk.**
> - Nay Pyi Taw tower sits in a dry-zone basin at 2.3 m3/m2 (64% above median) — cooling-tower bleed and no rainwater harvest.
> - Closing it to median = ~9,000 m3/yr in a water-stressed area (higher risk-weighted value than the raw volume).
> - **Decision:** the group target is met on average, but the stressed-basin site is the material exposure — install cooling-tower controls + rainwater capture there first.

## Related

- `energy-efficiency` (skill) — parallel intensity method for kWh.
- `waste-management` (skill) — sibling resource-efficiency metric.
- `esg-reporting` (skill) — water intensity is the GRI 303 disclosure.
