---
name: headcount-attrition
when: on_intent
description: Group-wide headcount and attrition analysis for City Holdings HR (~8,000 staff) — headcount by company/department, attrition/turnover rate, tenure, and attrition hotspots. Shows where people are leaving and how fast.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about headcount, attrition/turnover, joiners and leavers, tenure, or
  where the group is losing people. Data needed: an employee master (id, company, department, hire
  date, exit date, status, grade). Output: headcount by unit, annualised attrition %, tenure profile,
  and the department/company hotspots — PII-safe, aggregate only.
---

# headcount-attrition

City Holdings employs ~8,000 people across property, logistics, retail and more; turnover is a cost
and a capability leak that hides inside a group-level average. This skill reads the employee master
to show real headcount by company and department, how fast each unit loses people, and where the
attrition is concentrated — so HR intervenes in the two teams bleeding talent rather than reacting to
a flat group number.

## The method

1. **Headcount, point-in-time and average.** Active headcount as-of a date per company/department.
   For rates use `avg_headcount = (opening + closing) / 2` over the period — a single snapshot
   distorts the denominator.
2. **Attrition / turnover rate.** `attrition_% = leavers_in_period / avg_headcount × 100`, then
   **annualise** for sub-year periods (`× 12/months`). Split voluntary vs involuntary — they mean
   different things. Report group and per-unit.
3. **Joiners–leavers flow.** Net movement = joiners − leavers per unit; a stable headcount can still
   hide high churn (many in, many out) — show both flows, not just net.
4. **Tenure profile.** Distribution of `tenure_years` (< 1yr, 1–3, 3–5, 5+) and median tenure per
   unit. High leaver-share in the < 1yr band = an onboarding/fit problem, not a pay problem.
5. **Hotspots.** Rank departments/companies by annualised attrition (with a minimum headcount);
   flag any unit materially above the group rate and name it, with its leaver count and tenure skew.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never surface individual employees, names, or a cut so small it
  identifies a person. Suppress any group with headcount below a threshold (e.g. < 5) and say so.
- **Real numbers only; handle part-period.** A mid-period joiner/leaver counts pro-rata to
  avg_headcount — don't count a joiner as a full-period head or the rate is wrong.
- **Annualise + state the period.** A 3-month 4% is ~16% annualised; always label basis and window.
- **Voluntary vs involuntary separated.** Redundancies inflate "attrition" and mislead retention work.
- **Small-unit rates are noisy.** A 6-person team losing 1 = 17% — apply a minimum headcount before
  ranking hotspots, label thin units.
- **NULL company/department never wins.** Unmapped staff are a data gap, excluded from hotspot ranking.

## Output shape

- **KPIs:** group headcount, group annualised attrition %, voluntary share, median tenure.
- **Tables:** headcount by company/department · attrition % by unit (ranked) · tenure bands.
- **So-what:** the 1–2 hotspot units, their annualised rate vs group, and the tenure signal.
- Hand off to `dashboard-pro` for the org heatmap, `excel-workbook` for the unit-level table.

## Worked example

> **City Holdings HR — H1 attrition, group ~8,000.**
> Group annualised attrition **14.2%** (voluntary 11.0%). Logistics Last-Mile Ops: avg headcount 340,
> 41 leavers in 6 months → **24.1% annualised**, and **27 of 41 left inside their first year** — a
> first-year retention problem, not group-wide. Property back-office sits at 6%. **Decision:** target
> Last-Mile onboarding and 90-day check-ins; halving its first-year churn removes ~13 exits/6mo and
> pulls the group rate toward 13%. (Units < 5 staff suppressed.)

## Related

- `payroll-analysis` (skill) — the cost of the headcount and of replacing leavers.
- `dashboard-pro` (skill) — renders the company/department attrition heatmap.
- `data-quality-audit` (skill) — check the employee master (nulls, exit-date gaps) before trusting rates.
