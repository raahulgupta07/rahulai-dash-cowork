---
name: training-roi
when: on_intent
description: Training ROI analysis for City Holdings HR (~8,000 staff) — training cost vs productivity, performance and retention lift. Shows which programmes pay back and which are spend without measurable return, using matched before/after comparison.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about training ROI, L&D effectiveness, whether a programme paid off, or cost per
  outcome. Data needed: training records (employee, programme, cost, completion date) joined to an outcome
  (sales/productivity, rating, retention/exit). Output: cost per completion, before/after lift vs a comparison
  group, and an ROI ratio — PII-safe, aggregate only.
---

# training-roi

City Holdings spends real money training cashiers, pharmacists, kitchen staff and managers — but "we trained
1,200 people" says nothing about whether the group got anything back. The honest question is whether trained
staff sell more, rate higher, or stay longer than comparable untrained peers, net of what the programme cost.
This skill reads training records against outcomes to separate programmes that pay back from those that are pure
cost, so L&D budget moves to what works.

## The method

1. **Cost per completion.** `cost_per_completion = programme_cost / completions` (include trainer, materials,
   and where available the backfill/time-off cost — state which are in scope). The denominator of every ROI.
2. **Outcome lift (matched before/after).** For a productivity/sales metric: `lift = post_metric − pre_metric`
   for the trained group, compared against a similar untrained comparison group over the same window (difference-
   in-differences). This nets out seasonality and general trend — a raw post-only number over-credits training.
3. **Retention lift.** `retention_lift = trained_survival_% − comparison_survival_%` at a fixed horizon (e.g. 12
   months). Value it against replacement cost (from `headcount-attrition`/`payroll-analysis`).
4. **ROI ratio.** `ROI_% = (quantified_benefit − cost) / cost × 100`, where benefit = productivity gain and/or
   avoided replacement cost. State every assumption in the benefit; a soft benefit gets labelled, not inflated.
5. **Programme ranking.** Rank programmes by ROI (with a minimum cohort size); name the clear winners and the
   clear non-payers, each with cost and measured lift.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never surface an individual's training record, pay or outcome. Suppress cohorts
  with fewer than 5 completions before reporting lift or ROI, and say so.
- **Real numbers only; state the period, cost scope, and comparison group.** No comparison group = correlation, not ROI.
- **Difference-in-differences, not post-only.** Attribute only the lift over a comparable untrained group — self-
  selection (keen staff opt in) inflates naive numbers; flag it.
- **Don't fabricate soft benefits.** If a benefit can't be quantified from data, describe it qualitatively — never invent a figure.
- **Small cohorts are noisy.** Enforce the minimum cohort before ranking; label thin programmes.
- **NULL programme/cost never wins.** Unmapped or costless rows are a data gap, excluded from ROI ranking.

## Output shape

- **KPIs:** total L&D spend, completions, cost per completion, blended programme ROI %.
- **Tables:** programme ranking (cost/completions/productivity lift/retention lift/ROI) · comparison-group basis note.
- **Charts:** ROI-by-programme ranked bar, before/after lift. Hand off to `excel-workbook` for the programme table,
  `pdf-report` for the L&D board readout.
- **So-what:** the paying programme to scale and the non-payer to cut, each with cost and measured lift.

## Worked example

> **City Holdings HR — FY L&D review, spend ~MMK 480m.**
> "Retail service excellence" (620 completions, cost/completion ~MMK 95k): trained City Mart cashiers show a
> **+6.1% basket-conversion lift** vs a matched untrained store group over 3 months (raw post-only was +11%,
> halved once trend is netted out) → **ROI ~+140%**. "Generic e-learning compliance refresh" (410 completions):
> **no measurable retention or productivity lift** vs comparison → ROI ~−100% (pure cost). **Decision:** expand
> the service-excellence programme to Ocean stores, keep compliance training only to its statutory minimum.
> (Cohorts < 5 suppressed; benefit assumptions stated.)

## Related

- `headcount-attrition` (skill) — supplies the replacement cost that values retention lift.
- `payroll-analysis` (skill) — the cost base and staff-cost context for L&D spend.
- `performance-management` (skill) — ratings as an outcome signal for training effect.
