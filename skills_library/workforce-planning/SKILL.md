---
name: workforce-planning
when: on_intent
description: Workforce supply/demand/gap planning for City Holdings HR (~8,000 staff) — projected headcount supply vs role demand by unit, with the resulting hire/redeploy gap. Shows where the group will be short or over-staffed by role and when.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about workforce planning, supply vs demand, staffing gaps, future headcount needs,
  or hire/redeploy plans by role. Data needed: current headcount by role/unit, expected attrition, and a demand
  driver (sales/volume plan, new stores, target ratios). Output: projected supply, demand, gap by role/unit, and
  the fill plan — PII-safe, aggregate only.
---

# workforce-planning

City Holdings opens stores, pharmacies and kitchens and shifts volume across City Mart/Ocean, City Care, Seasons
and Pahtama/Premium — each move changes how many people the group needs, where, and by when. Planning off a
single group headcount misses the store that will be short 12 cashiers at peak while a back-office team carries
slack. This skill projects supply against role demand to size the real gap per unit, so recruiting, redeployment
and budget line up with the operating plan instead of reacting to vacancies.

## The method

1. **Baseline supply.** Current active headcount by role and unit, in FTE (part-timers pro-rated), as the start point.
2. **Project supply forward.** `supply(t) = headcount − expected_leavers(t) + committed_hires(t)`, using unit
   attrition (from `headcount-attrition`) and any in-flight hires. Attrition is the biggest driver — use the
   unit's own rate, not the group average.
3. **Demand.** Derive required FTE per role from the demand driver: `required_FTE = planned_volume / productivity_ratio`
   (e.g. sales per head, transactions per cashier, covers per kitchen head) plus step-changes for new-site openings.
4. **Gap.** `gap(t) = demand(t) − supply(t)` per role/unit. Positive = hire/redeploy need; negative = over-capacity
   to reassign or attrit down. Report by unit and timing, not just a group net (nets cancel a shortage against a surplus).
5. **Fill plan.** Split each positive gap into hire vs internal redeploy vs overtime; check the hire portion against
   `time-to-hire` lead times so reqs open early enough. Flag units where the gap can't be filled in time.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Plan in roles and FTE counts, never named individuals or cuts small enough to
  identify one. Suppress role/unit cells below a threshold (e.g. < 5) or roll them up, and say so.
- **Real numbers only; state the horizon and drivers.** A plan is scenario-dependent — label the volume assumption
  and the productivity ratios used.
- **Don't net gaps across units.** A surplus in back-office does not fill a store shortage — report per unit and role.
- **Use unit attrition, not group.** Applying the group rate hides the high-churn unit that drives most of the gap.
- **Redeploy realistically.** Only count internal moves the skill/geography actually allows; over-counting them
  under-sizes the hire plan.
- **NULL role/unit never wins.** Unmapped staff are a data gap, excluded from the plan, flagged for mapping.

## Output shape

- **KPIs:** projected group FTE gap, # units short at horizon, hire vs redeploy split, fill-by date risk count.
- **Tables:** supply/demand/gap by role and unit (timed) · fill plan (hire/redeploy/overtime).
- **Charts:** gap-by-unit ranked bar, supply-vs-demand over time. Hand off to `dashboard-pro` for the gap view,
  `excel-workbook` for the role plan.
- **So-what:** the 1–2 units with the largest un-fillable gap and the action, with FTE and timing.

## Worked example

> **City Holdings HR — 6-month plan, group ~8,000, 3 new City Care pharmacies opening.**
> Group supply falls from 8,020 to ~7,760 FTE after projected attrition, before hires. Demand rises ~+180 FTE
> from the openings plus peak-season retail. Net looks like a −40 gap — but per unit, **City Care needs +64
> pharmacy FTE** (only ~30 fillable via redeploy given licensing) while **corporate back-office carries ~+25 FTE
> slack**. The pharmacist gap can't be closed inside the 60-day pharmacist time-to-hire for the last opening.
> **Decision:** open pharmacist reqs now for the two later stores, phase the third opening two weeks, and freeze
> back-office backfill to reabsorb the slack. (Role cells < 5 rolled up.)

## Related

- `headcount-attrition` (skill) — the leaver rates that drive the supply projection.
- `time-to-hire` (skill) — lead times that decide whether a gap is fillable in time.
- `headcount-planning` (skill) — the budgeted-headcount view this operationalises by role.
