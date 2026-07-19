---
name: travel-expense
when: on_intent
description: Analyses City Holdings' travel & expense (T&E) spend — total and per-head, by category and business unit, plus policy-compliance rate — so the admin/finance team can control cost and catch out-of-policy claims. The facilities/admin T&E lens, in MMK.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "travel spend / T&E / expenses per head / are people within policy /
  out-of-policy claims / top spenders / airfare vs hotel / expense compliance". Needs expense
  claims with category, amount, employee/business-unit, date, and a policy flag or the limits to
  test against. Produces a T&E spend + per-head + compliance view with outliers surfaced.
---

# travel-expense

T&E is a soft cost that quietly compounds — a few out-of-policy hotels and a business unit travelling
twice the group norm add up across a year. This skill turns expense claims into a controllable picture:
total and per-head spend, where it goes by category, and the share that breaches policy, so City Holdings'
admin team enforces the policy on evidence and targets the units and categories actually driving the bill.

## The method

1. **Assemble claims** — per claim: category (airfare, hotel, meals, ground transport, other), amount (MMK), employee, business unit, date, and policy status (or the limits to test against).
2. **Total and per-head** — total T&E and spend per travelling head (total / distinct claimants) by business unit; per-head normalises unit size.
3. **Category mix** — each category's % of total; compare units to spot an outlier (e.g. hotel 2× norm).
4. **Policy compliance** — compliance rate = in-policy claims (or MMK) / total; test claims against limits (per-diem, class-of-travel, receipt threshold) where a flag isn't pre-set.
5. **Outliers** — top spenders, largest single claims, and repeat out-of-policy claimants; distinguish one big legitimate trip from a pattern.
6. **Rank** — highest per-head units and lowest compliance first — the enforcement and negotiation targets.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent a policy breach — a claim that can't be tested against a limit is UNVERIFIED, not "in policy" by default.
- **State the period and population.** Per-head over "claimants this quarter" ≠ over all staff; name which and the window.
- **Per-head, not raw total, compares units.** A large sales unit spending more is expected; per-head and category mix are the fair lens.
- **Out-of-policy ≠ fraud.** Flag for review, not accusation; a pre-approved exception is compliant — respect approval fields.
- **Note estimates.** Currency conversion, allocated group travel, and derived per-diems are assumptions — label them.

## Output shape

- **T&E line:** total spend (MMK) · spend per head · compliance rate % · highest per-head unit · top category.
- **Table:** business unit · total · per head · airfare/hotel/meals/transport mix · compliance %.
- **So-what:** the unit/category to tighten and the out-of-policy claims to review. Hand off to `dashboard-pro` for the T&E board, `excel-workbook` for the claims detail.

## Worked example

> **City Holdings T&E, Q2 2026:**
>
> Total 340M MMK across 210 travelling staff → **~1.62M MMK per head**.
> - Retail-Expansion unit = **2.9M per head** (1.8× group norm); hotels = 41% of its mix vs 28% group.
> - Policy compliance = **88%**; 26 claims breached the per-night hotel cap, 9 from the same three staff.
> - **So what:** the expansion unit's site-visit travel is legitimate but its hotel spend is the outlier — negotiate a corporate rate for the two most-visited cities and review the 9 repeat cap-breaches; both target the actual driver, not the whole travel budget.

## Related

- `space-utilization` (skill) — hybrid/office patterns behind travel volume.
- `facilities-management` (skill) — admin cost control alongside T&E.
- `portfolio-analysis` (skill) — travel tied to project rollouts and site visits.
