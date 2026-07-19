---
name: onboarding-analysis
when: on_intent
description: Onboarding and early-tenure analysis for City Holdings HR (~8,000 staff) — time-to-productivity (ramp), early attrition (30/60/90-day), and which onboarding cohorts/units ramp slow or quit fast. Shows where new hires fail to stick or perform across the group's businesses, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about onboarding effectiveness, new-hire ramp, time-to-productivity, early/first-year
  attrition, or 30/60/90-day quits. Data needed: new-hire records (hire date, unit, source, manager, exit date if
  gone) plus an early performance/productivity signal. Output: early-attrition rates, ramp time, and the weak
  cohorts — PII-safe, aggregate only.
---

# onboarding-analysis

Every new City Mart cashier, City Care assistant or Seasons kitchen hand that quits in the first 90 days is a
recruiting cost written off and a cover gap reopened — and high first-year churn is usually an onboarding or
fit problem, not a pay one. With thousands of hires a year, the group needs to see which entry cohorts, units and
sources ramp slowly or leave early, not just a flat "new-hire attrition" number. This skill reads early-tenure
data to show where onboarding is failing, so HR fixes the 90-day experience where it actually breaks.

## The method

1. **Early-attrition rates.** `attr@d_% = leavers_within_d_days / hires_in_cohort × 100` at 30, 60, 90 days and
   12 months, per cohort/unit/source. Use only hires with enough elapsed time to have reached the mark (don't count
   a 20-day-old hire in a 90-day denominator).
2. **Time-to-productivity (ramp).** Days from start until the new hire reaches a defined productivity threshold
   (e.g. % of the experienced-peer benchmark for sales/head, transactions, quality). Report **median ramp days** per role/unit.
3. **First-year retention curve.** Survival of each cohort over its first 12 months — the shape shows whether loss
   is front-loaded (fit/onboarding) or later (role/pay).
4. **Cohort/source cut.** Break early attrition and ramp by hiring source and by onboarding manager/unit — a source
   that delivers fast quitters is a `recruitment-funnel` quality problem; a unit with slow ramp is an onboarding one.
5. **Weak-cohort flag.** Rank units/sources by 90-day attrition and by ramp (minimum cohort size); name the worst
   with counts and the likely lever.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never surface an individual new hire, their ramp curve, or a cut small enough to
  identify one. Suppress cohorts below a threshold (< 5) before reporting a rate, and say so.
- **Real numbers only; state the period and the productivity benchmark.** Ramp is undefined without the threshold it's measured against.
- **Mind the maturity window.** Only count hires old enough to have reached each milestone — mixing fresh hires into
  a 90-day rate understates it.
- **Separate onboarding from sourcing.** Fast quitters by source = funnel/fit; slow ramp by unit = onboarding — the
  fix differs, so split them.
- **Small cohorts are noisy.** A 4-person intake losing 1 = 25% — enforce the minimum, label thin cohorts.
- **NULL unit/source never wins.** Unmapped hires are a data gap, excluded from cohort ranking.

## Output shape

- **KPIs:** 90-day attrition %, 12-month new-hire retention %, median ramp days, worst-cohort attrition.
- **Tables:** early attrition (30/60/90/12mo) by unit and source · ramp days by role/unit.
- **Charts:** first-year survival curve, 90-day attrition by unit bar. Hand off to `dashboard-pro` for the cohort
  view, `excel-workbook` for the cohort table.
- **So-what:** the worst onboarding unit and the worst source, each with the count and the lever.

## Worked example

> **City Holdings HR — new hires last 12 months, group ~8,000.**
> Group **90-day attrition 18%**, 12-month new-hire retention **68%**. The loss is front-loaded — most exits happen
> inside 60 days. **Seasons kitchen intakes hit 31% at 90 days** with a **median ramp of 34 days** (vs 21 group);
> new cooks are thrown onto the line without a structured buddy period. Separately, one agency source shows 90-day
> attrition of 40% — a fit problem at the funnel, not onboarding. **Decision:** introduce a 2-week structured
> buddy/checkpoint programme for kitchen intakes (targets both ramp and 60-day quits) and pause the low-fit agency
> source. (Cohorts < 5 suppressed.)

## Related

- `recruitment-funnel` (skill) — source quality behind fast-quitting cohorts.
- `headcount-attrition` (skill) — first-year band that this drills into; shares the leaver data.
- `training-roi` (skill) — the onboarding/training spend whose payback shows up in ramp and retention.
