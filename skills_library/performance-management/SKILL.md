---
name: performance-management
when: on_intent
description: Performance rating analysis for City Holdings HR (~8,000 staff) — rating distribution, calibration fairness across managers/units, and rating-vs-outcome links. Shows where ratings are inflated, skewed, or inconsistently applied, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about performance ratings, the rating distribution/curve, calibration, manager
  leniency, or whether ratings are fair/consistent. Data needed: appraisal records (employee unit, manager,
  rating, cycle, optional grade/tenure). Output: rating distribution, per-manager/unit skew vs group, and
  calibration outliers — PII-safe, aggregate only.
---

# performance-management

City Holdings appraises thousands of staff each cycle, and those ratings gate pay, promotion and succession.
When one manager rates everyone "exceeds" and another marks the same-quality team "meets", reward and progression
become unfair and the data underneath succession planning becomes noise. This skill reads appraisal records to
show the group rating shape, where individual managers or units diverge from it, and where calibration is needed —
so HR corrects inflation and inconsistency before it hardens into pay and promotion decisions.

## The method

1. **Rating distribution.** Count and % of employees per rating level (e.g. 1–5 or Below/Meets/Exceeds/Outstanding)
   group-wide and per company/department. This is the shape everything else compares against.
2. **Manager/unit skew.** Per manager or unit, `top_box_% = (exceeds+outstanding)/rated × 100` and mean rating vs
   the group. Flag units materially above/below group (apply a minimum ratee count) — the leniency/severity map.
3. **Calibration outliers.** Compute each unit's deviation from the group distribution (a simple mean-shift or
   chi-square-style gap); rank the largest divergences. These are the calibration-session priorities.
4. **Forced-distribution check (if a target curve exists).** Compare actual vs the intended curve per unit; report
   the gap, don't impose a curve where none is policy.
5. **Rating-vs-outcome sanity.** Where data allows, cross ratings with an independent signal (attrition of high vs
   low rated, promotion rate) — a high rating that predicts nothing suggests inflation. Association only, labelled.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never surface an individual's rating or a manager cut so small it identifies a
  ratee. Suppress managers/units with fewer than 5 ratees before ranking skew, and say so.
- **Real numbers only; state the cycle.** Ratings from different cycles or scales aren't comparable — label the window.
- **Skew is a flag, not a verdict.** A genuinely strong team can score high; present the divergence for calibration
  review, don't accuse a manager.
- **Small samples are noisy.** A 4-person team all "exceeds" is not evidence — enforce the minimum count.
- **Don't compare across scale changes.** A rescaled model breaks trend; note it rather than plot a false shift.
- **NULL/unrated never wins.** Missing ratings are a completion gap, excluded from the distribution, not a level.

## Output shape

- **KPIs:** group top-box %, mean rating, rating completion %, # units flagged for calibration.
- **Tables:** rating distribution (group + by unit) · manager/unit skew ranked vs group.
- **Charts:** distribution bar, unit-skew ranked bar. Hand off to `dashboard-pro` for the calibration view,
  `excel-workbook` for the manager table.
- **So-what:** the 1–2 units most divergent from group and the direction (inflation/severity), with ratee counts.

## Worked example

> **City Holdings HR — annual cycle, ~7,400 rated (94% completion).**
> Group top-box (Exceeds+Outstanding) **31%**, mean **3.4/5**. Ocean-retail store managers cluster at **top-box
> 58%** across 240 ratees — nearly double group — while Pahtama distribution sits at 19%. The Ocean skew is the
> largest calibration gap and shows up as inflation: high-rated Ocean staff attrit at the same rate as mid-rated,
> so the rating isn't discriminating. **Decision:** run a calibration session for Ocean store managers before pay
> and promotion decisions lock; re-anchor to the group curve. (Managers < 5 ratees suppressed.)

## Related

- `succession-planning` (skill) — consumes these ratings for bench strength; garbage-in risk if uncalibrated.
- `compensation-benchmark` (skill) — ratings gate merit pay; inflation leaks into the pay bill.
- `dashboard-pro` (skill) — renders the rating-distribution + calibration heatmap.
