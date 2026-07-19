---
name: absence-leave
when: on_intent
description: Absence and leave analysis for City Holdings HR (~8,000 staff) — absence rate, patterns (day-of-week, seasonal, unit), and Bradford Factor for frequent short-term absence. Shows where absenteeism concentrates and disrupts store/kitchen cover, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about absence/absenteeism, sick leave, leave patterns, lost days, or the Bradford
  Factor. Data needed: absence/leave records (employee unit, absence date(s), type, spell id) and headcount/
  working-days. Output: absence rate, pattern breakdown, Bradford distribution, and unit hotspots — PII-safe,
  aggregate only.
---

# absence-leave

Unplanned absence at City Holdings hits where it hurts most: a City Mart till, a City Care counter or a Seasons
kitchen line short-staffed at open, backfilled by overtime or left uncovered. A group absence average hides the
unit and the pattern — Monday spikes, one shift, a cluster of frequent short spells — that actually breaks cover.
This skill reads leave records to show the real absence rate, its shape, and who is absent frequently (via the
Bradford Factor), so HR targets the disruptive pattern rather than policing everyone.

## The method

1. **Absence rate.** `absence_% = absence_days / (headcount × scheduled_working_days) × 100` over the period, group
   and per unit. Separate planned (annual/parental) from unplanned (sickness) — only unplanned drives the cover problem.
2. **Bradford Factor.** Per employee `B = S² × D` where `S` = number of separate absence spells and `D` = total
   absence days in the window. It weights frequent short absences (disruptive to rostering) far above one long
   spell. **Report the distribution and count above thresholds only — never single out a person.**
3. **Patterns.** Absence by day-of-week (Monday/Friday skew), by month/season, by shift, and by absence type.
   These point at cause — rostering, morale, or genuine seasonal illness.
4. **Unit hotspots.** Rank companies/departments by unplanned absence rate (minimum headcount applied); name the
   units materially above group with their rate and dominant pattern.
5. **Cost of cover.** Where data allows, translate lost days into overtime/backfill cost (link `payroll-analysis`)
   so the size of the problem is in money, not just days.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Bradford and absence are individually sensitive — report distributions and unit
  aggregates, never a named person or a cut small enough to identify one. Suppress units below a threshold (< 5)
  and say so. Absence can touch health data: keep it aggregate and purpose-limited.
- **Real numbers only; state the period and working-day basis.** Absence % is meaningless without its denominator.
- **Separate planned from unplanned.** Annual leave isn't absenteeism — mixing them inflates the rate.
- **Bradford flags review, not punishment.** A high score prompts a supportive conversation; the analytics never
  auto-label misconduct.
- **Small units are noisy.** One long-term-sick employee spikes a small team — apply the minimum headcount, label thin units.
- **NULL unit/type never wins.** Unmapped records are a data gap, excluded from hotspot ranking.

## Output shape

- **KPIs:** group unplanned absence %, avg absence days/head, % staff above the Bradford review threshold, est. cover cost.
- **Tables:** absence rate by unit (ranked) · pattern breakdown (day/season/type) · Bradford distribution (banded).
- **Charts:** absence-by-day heatmap, unit ranked bar. Hand off to `dashboard-pro` for the pattern heatmap,
  `excel-workbook` for the unit table.
- **So-what:** the hotspot unit and the dominant pattern, with rate and estimated cover cost.

## Worked example

> **City Holdings HR — H1 absence, group ~8,000, 5-day scheduled week.**
> Group unplanned absence **3.4%** (~7.2 days/head annualised). Strong **Monday skew** in Ocean stores and a
> **Seasons kitchen hotspot at 6.1%** vs group 3.4. Bradford: **4.2% of staff above the 200 review threshold**,
> concentrated in the same kitchen unit — frequent short spells, not long-term sickness. Estimated backfill/
> overtime cost of the kitchen hotspot ~MMK 34m for the half. **Decision:** review Seasons kitchen rostering and
> run supportive return-to-work conversations for the frequent-absence group; the Monday pattern suggests a
> shift-design fix, not a sickness one. (Units < 5 suppressed; no individuals named.)

## Related

- `payroll-analysis` (skill) — values lost days as overtime/backfill cost.
- `employee-engagement` (skill) — absence patterns often track disengagement hotspots.
- `headcount-attrition` (skill) — persistent high absence often precedes exits.
