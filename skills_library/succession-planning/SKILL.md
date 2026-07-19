---
name: succession-planning
when: on_intent
description: Succession-planning analysis for City Holdings HR (~8,000 staff) — bench strength and ready-now/ready-later cover for key roles, plus single-point-of-failure and key-person risk. Shows which critical roles have no credible successor across the group's businesses, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about succession, bench strength, key-role cover, ready-now successors, or
  key-person/single-point-of-failure risk. Data needed: key-role register, incumbents, identified successors with
  readiness, plus retirement/flight-risk signals. Output: bench-strength ratios, cover by role, and the exposed
  key roles — PII-safe, aggregate only.
---

# succession-planning

City Holdings depends on a set of critical roles — regional store leaders, pharmacy supervisors, executive chefs,
distribution managers, finance controllers — whose sudden loss would disrupt an entire business line. "We have a
talent pipeline" is not an answer; the question is which specific key roles have a credible, ready successor and
which are one resignation away from a hole. This skill reads the succession register to show bench strength and
cover per key role, and to surface the single points of failure, so the group builds depth where it's genuinely thin.

## The method

1. **Define the key-role set.** The critical positions in scope (by impact/criticality flag), so bench strength is
   measured against roles that matter, not every seat.
2. **Bench strength.** Per key role, count identified successors by readiness: **Ready-now**, **Ready 1–2 yrs**,
   **Ready 3+ yrs**. `bench_ratio = successors / key_roles`; the sharper metric is `% of key roles with ≥1 ready-now`.
3. **Cover classification.** Each key role → Well-covered (≥2 ready or 1 ready-now + pipeline) / Thin (1, not
   ready-now) / **Exposed** (no credible successor). The exposed set is the headline risk.
4. **Key-person / SPOF risk.** Cross exposed roles with incumbent risk signals — near retirement, high flight-risk
   (link `turnover-prediction`), unique skill — to rank which gaps are most urgent.
5. **Successor concentration.** Flag one high-potential named as successor to many roles (a hidden SPOF — if they
   leave, several plans collapse) and roles whose only successor is themselves at high risk.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Succession data is highly sensitive (it discusses named individuals' futures).
  Report role-level coverage and counts; never expose an individual's successor status, potential rating, or a
  cut that identifies a person outside the confidential HR process. Suppress thin breakdowns (< 5) and say so.
- **Real numbers only; state the register date and key-role definition.** Coverage means nothing without which roles are in scope.
- **Readiness is a judgement — treat it as such.** Ready-now counts are only as good as calibration; note if the
  register is stale or uncalibrated rather than reporting false depth.
- **Don't double-count a successor.** One person named against many roles is concentration risk, not multiplied bench.
- **Exposed ≠ vacant.** An exposed role is filled today but has no plan — the analysis is about resilience, not headcount.
- **NULL/unassessed roles never win.** Unmapped key roles are a data gap, excluded from coverage %, flagged for review.

## Output shape

- **KPIs:** # key roles, % with ≥1 ready-now successor, # exposed roles, # successor-concentration flags.
- **Tables:** cover by key role/business (ready-now / 1–2 / 3+ / exposed) · exposed roles ranked by incumbent risk.
- **Charts:** bench-strength by business bar, cover-status stacked. Hand off to `pdf-report` for the talent-review
  board pack, `excel-workbook` for the role register.
- **So-what:** the top exposed key roles and the build action (develop internal / hire / knowledge-transfer), with counts.

## Worked example

> **City Holdings HR — annual talent review, 46 key roles across the group.**
> **63% of key roles have ≥1 ready-now successor**; **9 roles are Exposed** (no credible successor). Ranking the
> exposed set by incumbent risk, the sharpest is **City Care regional pharmacy lead** — the incumbent is near
> retirement and the licensed talent pool is thin. Separately, one high-potential is named as successor to **4**
> distribution roles — a concentration risk that would collapse several plans at once if they left. **Decision:**
> start an 18-month development-plus-external-hire track for the pharmacy lead now, and broaden the distribution
> successor slate beyond the single name. (Individual successor identities kept inside the confidential review.)

## Related

- `turnover-prediction` (skill) — incumbent flight-risk that prioritises which exposed roles are urgent.
- `performance-management` (skill) — the calibrated ratings/potential feeding readiness judgements.
- `workforce-planning` (skill) — the role demand that defines which positions are critical.
