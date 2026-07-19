---
name: effective-tax-rate
when: on_intent
description: Analyse City Holdings' effective tax rate (ETR) — total tax expense (current + deferred) over pre-tax profit, by company and group, reconciled to Myanmar's statutory corporate rate. Myanmar-tax tool. Pick this when someone asks "what's our effective tax rate", "why is our tax higher than statutory", "ETR reconciliation", or "tax as % of profit".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about the effective tax rate / ETR / tax as a percentage of profit / why
  book tax differs from the statutory rate, for a company or the group. Needs pre-tax profit (PBT),
  current tax and deferred tax expense, and the reconciling items (non-deductibles, exemptions,
  incentives), in MMK. Produces the ETR, a statutory-to-effective reconciliation, and per-company comparison.
---

# effective-tax-rate

The effective tax rate is what tax actually costs City Holdings per kyat of profit — often well above or
below Myanmar's headline corporate rate because of non-deductible costs, tax incentives, exempt income and
prior-year adjustments. This skill computes ETR from the real tax charge and pre-tax profit, then bridges
the statutory rate to the effective rate line by line, so an unusual ETR is explained rather than accepted.

## The method
1. **ETR.** `ETR = Total tax expense / Pre-tax profit`, where `Total tax = current tax + deferred tax`.
   Use total tax (not just cash tax paid) over PBT for the accounting ETR.
2. **Expected tax.** `Expected tax = PBT × statutory rate` (Myanmar corporate income tax rate — state the
   rate/year you apply as an assumption; it has changed over time).
3. **Reconcile statutory → effective.** Start at the statutory rate and add/subtract the effect of:
   permanent differences (non-deductible expenses `+`, exempt/incentivised income `−`), tax incentives/
   holidays (`−`), under/over-provision from prior years, and unrecognised losses. Each item as a % of PBT;
   they sum from the statutory rate to the ETR.
4. **Current vs deferred split.** Show how much of the charge is current (payable now) vs deferred (timing) —
   a high ETR driven by deferred tax is a timing story, not a cash story.
5. **Compare** ETR by company and vs prior year; a company far off the group ETR usually carries an
   incentive, a loss position, or a large permanent difference.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; state the period and the statutory rate assumed (flag it as an
  assumption — Myanmar's rate and incentive regime change; confirm the year's rate, do not give legal advice).
- **Total tax over PBT** — don't confuse ETR (accounting) with the cash tax rate (tax paid / PBT); state which.
- The statutory-to-effective bridge must **reconcile exactly** to the ETR; an unexplained residual means a
  reconciling item is missing, don't plug it.
- Currency = MMK; report each company then the group (group ETR is total tax / total PBT, not an average of ETRs).
- **Losses distort ETR** — a company with a pre-tax loss produces a meaningless or negative ETR; handle separately.
- Never fabricate a tax charge, PBT, or reconciling item to hit a "clean" rate.

## Output shape
- A reconciliation waterfall: statutory rate → (+non-deductibles, −exempt/incentive, ±prior-year) → ETR.
- A company table: PBT · current tax · deferred tax · total tax · ETR, with a group row and prior-year delta.
- KPI tiles: group ETR, statutory rate, gap (ETR − statutory), current/deferred split.
- For a file, hand off to `excel-workbook` (ETR reconciliation) or `pdf-report`.

## Worked example
> **"Why is our group ETR 26% when the statutory rate is 22%?"** Group PBT 8.0bn, total tax 2.08bn → ETR 26%.
> The bridge: statutory 22% + 5.0% non-deductible entertainment/penalties + 0.5% prior-year under-provision
> − 1.5% from a City Care incentive-exempt line = 26%. Of the 2.08bn, 1.9bn is current and 0.18bn deferred.
> **Decision:** the ETR premium is real and mostly non-deductible spend — review the entertainment/penalty
> lines for what can be substantiated as deductible; the deferred portion is timing and will reverse. Rate
> assumed = 22% for the year (confirm).

## Related
- `tax-provision` — computes the current + deferred tax charge this ETR divides by.
- `tax-reconciliation` — reconciles the booked charge to what was filed and paid.
- `pnl-consolidation` — the pre-tax profit basis for the rate.
