---
name: diversity-inclusion
when: on_intent
description: Diversity & inclusion analysis for City Holdings HR (~8,000 staff) — workforce representation across levels/functions and pay-equity gaps, reported strictly in aggregate. Shows where representation thins by seniority and where like-for-like pay gaps exist, with hard anonymity suppression.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about diversity, gender/representation mix, the pay gap, or pay equity. Data needed:
  employee records with demographic group (aggregate categories only), level/function, and pay. Output:
  representation by level/function, the representation "leak" up the hierarchy, and adjusted pay-gap figures —
  aggregate ONLY, with strict small-group suppression.
---

# diversity-inclusion

A fair, representative workforce is both a values commitment and a business one for City Holdings across its
retail, pharmacy, F&B and distribution businesses. A single "48% women" headline hides the pattern that matters:
representation that thins at each step up the hierarchy, and pay gaps that survive once role and level are held
constant. This skill reads workforce data to show representation by level and function and true like-for-like pay
gaps — reported only in aggregate, with anonymity protected first — so leadership acts on real inequity, not noise.

## The method

1. **Representation by level and function.** Share of each demographic group at every grade/level and in each
   function. The gradient up the levels is the headline — where a group is well-represented at entry but thin at management.
2. **Representation "leak".** For each level transition, `share(level n+1) − share(level n)` per group — the point
   in the hierarchy where representation drops shows where progression stalls.
3. **Unadjusted pay gap.** `gap_% = (median_ref − median_group) / median_ref × 100` on total pay — the headline
   figure. Report median AND mean (mean is sensitive to a few high earners).
4. **Adjusted (like-for-like) pay gap.** Recompute within the same level/role/function (or via a simple controlled
   regression). The gap that remains after controlling for role is the equity signal; the difference between
   unadjusted and adjusted is largely a representation/mix effect — label both, don't conflate.
5. **Segment flags.** Name the level or function with the largest adjusted gap or steepest representation leak
   (with sufficient group size), as the priority for review.

## Interpretation rules (guardrails)

- **Aggregate ONLY — strictest suppression.** Never surface an individual or any cell small enough to identify a
  person; suppress any group below a threshold (e.g. < 5, or higher where re-identification is easy) and say so.
  Use only aggregate demographic categories the organisation lawfully holds and the employee consented to.
- **Adjusted vs unadjusted — never conflate.** State clearly which gap is which; an unadjusted gap is mostly a
  mix effect, an adjusted gap is the like-for-like signal.
- **Real numbers only; state the period and population.** Pay-gap figures depend on who's in scope (FTE, pay
  elements) — declare it.
- **Association, not accusation.** An adjusted gap flags where to review pay decisions, not proof of intent.
- **Small groups are both noisy and re-identifying.** Enforce suppression before any breakdown — twice the reason.
- **NULL/undisclosed never wins.** Blank demographics are excluded and reported as coverage, never inferred.

## Output shape

- **KPIs:** overall representation mix, representation at top two levels, median unadjusted pay gap, median adjusted pay gap.
- **Tables:** representation by level and function (suppressed where thin) · adjusted vs unadjusted pay gap by function.
- **Charts:** representation-by-level pyramid, pay-gap bar (adjusted vs unadjusted). Hand off to `pdf-report` for
  the governance readout, `dashboard-pro` for the representation view.
- **So-what:** the level where representation leaks and the function with the largest adjusted gap, with the review action.

## Worked example

> **City Holdings HR — annual D&I read, group ~8,000 (aggregate categories, consented).**
> Women are **51% of frontline retail** but **28% of store-management** and **19% of senior leadership** — a clear
> representation leak at the frontline→management step. Unadjusted median pay gap **11%**; once level and function
> are held constant the **adjusted gap falls to 2.4%** — so most of the headline gap is a seniority-mix effect,
> concentrated in that same progression bottleneck, with a small residual equity gap in one distribution function.
> **Decision:** target the frontline-to-management progression pipeline (sponsorship, transparent promotion
> criteria) and review the residual adjusted gap in that function. (All groups < 5 suppressed; no individuals shown.)

## Related

- `compensation-benchmark` (skill) — the pay-band context underneath the pay-equity analysis.
- `performance-management` (skill) — rating fairness feeds progression, a driver of the representation leak.
- `succession-planning` (skill) — diverse bench strength for the levels where representation thins.
