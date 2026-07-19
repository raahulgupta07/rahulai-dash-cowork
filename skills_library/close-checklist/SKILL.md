---
name: close-checklist
when: on_intent
description: A reusable controllership close checklist and controls for City Holdings — the standard task/control list per entity with owners and evidence, testing completeness of accruals, cut-off, and reconciliations before the trial balance locks. The "did we do everything, and can we prove it" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks for the close checklist, the standard controls for period-end,
  a completeness/cut-off review, whether all accruals are booked, or evidence that each close
  control was performed. Needs the checklist template (task, control, owner, evidence) + the
  period's completion status; produces the checklist with each control PASS/FAIL/NOT-DONE and the
  completeness/cut-off exceptions.
---

# close-checklist

A close is only trustworthy if the same controls run every period and each one leaves evidence.
This skill holds City Holdings' standard close checklist — the recurring tasks and controls (cut-
off, accruals completeness, reconciliations cleared, JE review, intercompany matched, statements
tied) — and tests each entity's period against it, so nothing is silently skipped. Unlike a live
tracker of *where we are*, this is the *definition of done*: the completeness and cut-off tests
that prove the period captured everything it should. Accuracy matters because a control marked
"done" without evidence, or a missing accrual, means the group signs off on an incomplete close.

## The method

1. **Load the standard checklist** grouped by control area: cut-off, accruals & provisions,
   reconciliations, journal review, intercompany, fixed assets/depreciation, tax, statement ties.
   Each item = task · control objective · owner · required evidence.
2. **Mark each control** `PASS` (done + evidence attached), `FAIL` (done but exception), or
   `NOT-DONE` (no evidence). No evidence = NOT-DONE, not PASS.
3. **Test cut-off.** Sample transactions each side of period-end (last/first invoices, GRNs,
   shipments): does each sit in the correct period? A revenue or cost booked in the wrong period is
   a cut-off exception.
4. **Test accrual completeness.** For known recurring costs (utilities, rent, payroll, interest,
   audit, bonuses), confirm an accrual exists where no invoice landed. `expected accruals − booked
   accruals` = the completeness gap. Compare accrual amounts to prior periods for reasonableness.
5. **Confirm dependent gates.** All reconciliations cleared, all IC matched, JE review done,
   statements tied — each is a checklist line that gates TB lock.
6. **Roll up readiness:** the entity passes only when every control is PASS; the group passes only
   when every entity passes.

## Interpretation rules (guardrails)

- Evidence-based only — a control is PASS only with real evidence (recon, sign-off, sample);
  state period, entity, currency (MMK). Never mark a control done because it "usually is".
- Completeness is a positive test: prove the accrual exists, don't assume absence of an invoice
  means nothing is owed. A missing accrual understates cost — flag the expected amount.
- Cut-off exceptions are findings even if immaterial individually — a pattern of wrong-period
  postings signals a process gap.
- Ties must hold and recons must be cleared before the checklist reports "ready to lock" — a single
  open control blocks the entity.
- Flag data gaps (no evidence field, checklist item not applicable-but-undocumented) rather than
  inferring a pass.

## Output shape

- **Checklist header:** period · entity/entities · controls PASS / FAIL / NOT-DONE · ready-to-lock?
- **Control grid:** area · task · owner · status · evidence · exception note.
- **Completeness & cut-off panel:** expected vs booked accruals (gap in MMK), cut-off sample results.
- **So-what:** the controls that block lock and the completeness gaps to close first.
- Hand off to `excel-workbook` for the checklist register, `pdf-report` for the close control memo;
  feed control status to `month-end-close` and `journal-entry-review`.

## Worked example

> **User:** "Run the close checklist for CH Trading, June."
>
> **NOT ready to lock — 18 controls: 15 PASS · 1 FAIL · 2 NOT-DONE.**
> - Accrual completeness gap: **utilities accrual missing (~9,000,000 MMK expected** from prior-period
>   run-rate, no June invoice) → cost understated, book it.
> - Cut-off exception (FAIL): a 14,000,000 MMK sales invoice dated July-1 for goods shipped June-29 →
>   pull into June revenue.
> - NOT-DONE: fixed-asset depreciation sign-off, tax provision review — no evidence attached.
> - **Action:** book the utilities accrual, correct the cut-off, complete the 2 sign-offs, then lock.
>   All amounts MMK.

## Related

- `month-end-close` (skill) — tracks live progress against this checklist's controls.
- `journal-entry-review` (skill) — the JE control on this checklist.
- `account-reconciliation` (skill) — the reconciliation controls this checklist confirms.
