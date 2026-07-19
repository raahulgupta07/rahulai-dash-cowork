---
name: account-reconciliation
when: on_intent
description: Reconcile a general-ledger account to its sub-ledger, bank statement, or source system for the controllership close at City Holdings — tie the balance, identify unreconciled items, and age them. The "does the GL agree to source, and what's the difference" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to reconcile an account (bank, AR/AP sub-ledger, payroll clearing,
  fixed-asset register, suspense), find/explain a GL-vs-source difference, or age reconciling
  items. Needs the GL balance + the source/sub-ledger balance + open items; produces a
  reconciliation with a signed difference decomposed into aged reconciling items.
---

# account-reconciliation

A reconciliation proves the GL balance is real by tying it to an independent source. The GL says
one number; the bank/sub-ledger says another; the gap must be fully explained by legitimate
timing items (in-transit, unpresented cheques, deposits not yet cleared) — anything left over is
an error or a missing entry. For City Holdings' close, an unreconciled control account cannot be
signed off, so getting to a fully-explained difference (residual = 0) is the pass/fail bar.
Accuracy matters because a reconciliation that "balances" by plugging a suspense figure hides a
real loss.

## The method

1. **State both sides.** GL closing balance (period, entity, currency MMK) vs source balance
   (bank statement / sub-ledger control / system extract) as of the same cut-off date.
2. **Compute the raw difference.** `difference = GL_balance − source_balance`. If 0 and no open
   items, the account is clean — stop and record.
3. **List reconciling items** with sign and date: unpresented cheques (−), deposits in transit (+),
   bank charges/interest not booked, sub-ledger postings not in GL, GL entries not in sub-ledger.
4. **Tie out.** `source_balance + Σ(reconciling_items) = GL_balance` must hold exactly. The residual
   after all known items is the *unexplained* difference — that is the real finding.
5. **Age the open items.** For each: `age_days = close_date − item_date`, bucket 0–30 / 31–60 /
   61–90 / 90+. Old reconciling items (e.g. an unpresented cheque > 90 days, an AR item > 90 days)
   are stale and must be investigated/written back, not carried forever.

## Interpretation rules (guardrails)

- Real numbers only — pull GL and source balances from the actuals; state period, entity, and
  currency (MMK). A foreign-currency bank account reconciles in its own currency first, then the
  MMK-translated balance is checked separately (rate difference is its own line, not a plug).
- The tie must balance to the cent: `source + reconciling items = GL`. If it doesn't, report an
  **unexplained difference**, never a suspense plug — a forced balance is the failure mode.
- Aged items are findings: an item unreconciled > 90 days is a control exception even if the
  account "nets to zero".
- Flag data gaps (missing bank statement, sub-ledger not closed) and stop — never fabricate a
  reconciling item to make it tie.

## Output shape

- **Verdict:** RECONCILED (residual 0) / UNRECONCILED (residual X MMK) + the account, entity, period.
- **Recon statement:** GL balance, source balance, each reconciling item (sign, date, MMK), residual.
- **Aging table:** open items bucketed 0–30 / 31–60 / 61–90 / 90+ with the oldest called out.
- Hand off to `excel-workbook` for the recon working, `pdf-report` for the signed recon, feed the
  clear/unclear status to `month-end-close`.

## Worked example

> **User:** "Reconcile the CH Trading main bank account for June."
>
> **UNRECONCILED — residual 1,250,000 MMK unexplained.**
> - GL 84,300,000 − bank statement 82,900,000 = **1,400,000** raw difference.
> - Reconciling items: unpresented cheques −3,100,000 (0–30d), deposit in transit +2,850,000 (0–30d),
>   bank charges not booked +2,900,000. Tie: 82,900,000 − 3,100,000 + 2,850,000 + 2,900,000 = 85,550,000
>   ≠ GL 84,300,000 → **residual 1,250,000**.
> - Oldest item: a 92-day unpresented cheque (400,000) — stale, investigate.
> - **Action:** book the 2,900,000 bank charge, chase the residual before sign-off; do NOT plug to
>   suspense.

## Related

- `intercompany-reconciliation` (skill) — the same tie-out logic across sister companies.
- `balance-sheet-review` (skill) — where these reconciled control accounts get sanity-checked.
- `month-end-close` (skill) — a cleared recon is the gate this skill reports up.
