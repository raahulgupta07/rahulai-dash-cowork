---
name: tax-reconciliation
when: on_intent
description: Reconcile City Holdings' tax filed vs booked vs paid — tie the tax return, the tax charge/liability in the books, and the cash remitted, and explain every difference by company and tax type. Myanmar-tax tool. Pick this when someone asks "does our tax return match the books", "filed vs paid tax", "reconcile the tax liability", or "why is tax payable different from what we filed".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to reconcile tax filed vs booked vs paid / tie the tax return to the ledger /
  explain a tax-payable or tax-paid difference, for a company, tax type (income tax / CT / SGT / WHT), and
  period. Needs the amounts filed (returns), the tax expense/liability booked, and cash paid to the
  authority (MMK). Produces a filed-vs-booked-vs-paid bridge and an aged list of unresolved differences.
---

# tax-reconciliation

Three numbers should agree but often don't: the tax City Holdings *filed* on a return, the tax it *booked*
in the ledger, and the tax it actually *paid* in cash. Gaps come from timing (a filed liability not yet
paid), estimates (a booked provision that differed from the final return), or errors (a missed payment,
wrong period, withholding not offset). This skill ties all three per company and tax type and leaves every
difference explained — not plugged.

## The method
1. **Assemble three columns** per company / tax type / period: **Filed** (return amount), **Booked** (tax
   charge + closing liability in the ledger), **Paid** (cash remitted, incl. advance/withholding credits).
2. **Filed vs booked.** `Diff₁ = Filed − Booked`. A difference = a provision-vs-final-return true-up
   (over/under-provision) → adjust the books or record the prior-year item; explain, don't net away.
3. **Booked vs paid.** `Diff₂ = Booked liability − Paid`. The residual should equal the closing tax
   payable/receivable on the balance sheet — confirm it ties. Advance tax and withholding-tax credits reduce
   cash due and must be applied.
4. **Age the open items.** Bucket unresolved differences and unpaid assessed amounts by age (current /
   30–90 / 90+ / overdue). An overdue filed liability risks penalty and interest — escalate.
5. **Roll to the balance sheet.** The reconciled net (filed/assessed − paid − credits) must equal the tax
   payable/receivable carried; a leftover is an unexplained difference to investigate.

## Interpretation rules (guardrails)
- Real numbers only; state the company, tax type, and period. Reconcile like-for-like (same tax, same period).
- **Three-way, not two-way** — filed, booked and paid are distinct; a filed=paid check misses a booking
  error, a booked=paid check misses a return mismatch.
- **Timing vs error** — separate a not-yet-paid filed liability (timing) from a genuine discrepancy; only
  the residual after timing and credits is a problem.
- Apply **advance tax and withholding credits** against the liability before calling cash short.
- Currency = MMK, per legal entity (tax is filed by company); don't net across companies or tax types.
- This is a reconciliation aid, not tax advice — a penalty/interest exposure is flagged for confirmation
  with the return and the authority, not asserted as legal fact. Never fabricate a payment or a filed figure.

## Output shape
- A three-way bridge per company/tax type: Filed → (±true-up) → Booked → (−paid, −credits) → closing payable.
- An exceptions table: unresolved differences and overdue items with amount, cause, age bucket.
- KPI tiles: total tax payable, total unreconciled, overdue amount, largest single difference.
- For a file, hand off to `excel-workbook` (tax reconciliation schedule) or `pdf-report`.

## Worked example
> **"Does City Mart's income tax tie out this year?"** Filed 671m, booked charge 700m → a 29m over-provision
> (the year-end estimate exceeded the final return) → true up the books by 29m. Payments: 500m in quarterly
> advances + 120m withholding credits = 620m applied against the 671m filed → 51m still payable, which ties
> to the closing income-tax payable on the balance sheet. One 8m advance was posted to the wrong period.
> **Decision:** book the 29m true-up, correct the mis-posted advance, and settle the 51m before the due date
> to avoid interest. Confirm the assessed position against the filed return.

## Related
- `tax-provision` — the booked charge and liability this reconciles against the return.
- `effective-tax-rate` — a large true-up here moves the ETR; feed it back.
- `bank-reconciliation` — confirms the cash tax payments actually left the bank.
