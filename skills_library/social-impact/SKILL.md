---
name: social-impact
when: on_intent
description: Quantifies City Holdings' social footprint — community investment, local employment, and local sourcing — the ESG/sustainability skill that turns HR, procurement, and CSR data into the "S" metrics for the group's board and GRI social disclosures.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "social impact / community investment / local jobs / local
  employment / local sourcing / our S metrics / CSR results". Needs community-spend, workforce
  (headcount by locality/gender), and procurement (supplier spend by origin) data per period.
  Produces community-investment, local-employment %, and local-sourcing % KPIs vs target.
---

# social-impact

City Holdings' licence to operate in Myanmar rests on being seen to employ locally, buy locally, and invest in its communities. This skill turns HR, procurement, and CSR ledgers into the "S" of ESG — measurable community-investment, local-employment, and local-sourcing rates — so social claims in the board pack and GRI 401/413/204 disclosures are backed by numbers, not narrative.

## The method

1. **Community investment.** `community investment = Σ CSR cash + in-kind (valued)`; express as total and as `% of pre-tax profit`. State the period and what counts (donations, programmes, volunteering-hours-valued).
2. **Local employment.** `local employment % = local-hire headcount / total headcount × 100`, per site/region. Cut by gender and management level where asked (diversity lens).
3. **Local sourcing.** `local sourcing % = local-supplier spend / total procurement spend × 100`. Define "local" (national vs same-region) and state it.
4. **Beneficiary reach.** Where programmes report reach, sum people/communities served — count once, no double-counting across programmes.
5. **Vs target & trend.** Compare each KPI to target, Δ vs prior period, and break down by business unit to find leaders and laggards.

## Interpretation rules (guardrails)

- **Real numbers only.** State the period, the unit (MMK, headcount, %), and the definition of "local". No invented CSR totals or reach figures.
- **Define "local" once and hold it.** National-vs-regional sourcing gives very different percentages — pick one, cite it, don't switch mid-report.
- **Value in-kind conservatively and flag it.** Volunteer-hours and donated goods are estimates — state the valuation basis.
- **No double-counting reach.** A beneficiary in two programmes is one person; sum uniquely.
- **Percentages need a denominator.** A local-hire % is meaningless without total headcount — always show both.

## Output shape

- **Headline:** community investment (MMK & % of profit) · local employment % · local sourcing % · period.
- **Breakdown table:** metric · by business unit/region · value · vs target · Δ.
- **Diversity cut:** local employment by gender / management level where relevant.
- Hand off to `esg-reporting` (GRI 401/204/413), `pdf-report`/`deck-pro` for the board social section, `excel-workbook` for the CSR register.

## Worked example

> **FY2026, City Holdings group:**
> **Community investment MMK 1.9bn (0.8% of pre-tax profit); local employment 91%; local sourcing 47% (target 40%, met).**
> - Local employment strong overall but only 22% of management is local-hire — the diversity gap, not the headline.
> - Local sourcing beat target, driven by retail's Myanmar-grower produce programme; logistics still 70% imported parts.
> - **Decision:** the S-pillar is green on the headlines but the local-management ratio is the real board question — set a management-localisation target for next year.

## Related

- `esg-reporting` (skill) — these are the GRI 401/204/413 social disclosures.
- `internal-comms` (skill) — workforce reach overlaps the employment base.
- `deck-pro` / `pdf-report` (skills) — the board social-impact section.
