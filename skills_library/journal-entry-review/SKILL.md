---
name: journal-entry-review
when: on_intent
description: Review journal entries for errors and unusual postings during the controllership close at City Holdings — large, round-number, weekend/after-hours, back-dated, self-approved, and reversing entries. The "which JEs need a human look before we lock the TB" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to review journal entries, find unusual/risky postings, run a
  JE risk scan, check manual entries, or vet top-of-book adjustments before TB lock. Needs the
  JE line detail (entity, date, account, debit/credit, preparer, approver, source, description);
  produces a risk-ranked list of entries to inspect with the reason each was flagged.
---

# journal-entry-review

Manual journal entries are where close errors and override risk concentrate — a mistyped amount,
a debit and credit that don't balance, a large adjustment posted late on a weekend with no
description, or an entry the preparer also approved. This skill scans the period's JEs against
deterministic risk rules and surfaces the handful worth a human look, so the controller reviews
by exception rather than reading every line. Accuracy matters because the flagged set is the
control — a missed round-number top-side entry can misstate the group's results.

## The method

Score each entry against risk rules; an entry can trip several (severity = worst rule):

1. **Balance check (hard).** Every JE must have `Σ debits = Σ credits`. Any out-of-balance entry
   is a CRITICAL data/error flag first.
2. **Large.** Amount ≥ a materiality threshold (per entity, e.g. 50,000,000 MMK) — the bigger the
   entry the bigger the misstatement if wrong.
3. **Round number.** Amount is a suspiciously round figure (exact millions, `mod 1,000,000 = 0`) —
   estimates/plugs rather than transaction-derived values.
4. **Timing.** Posted on a weekend/holiday, after hours, or *back-dated* (posting date ≠ effective
   period). Off-hours manual entries near cut-off are override-prone.
5. **Segregation of duties.** `preparer = approver`, or unapproved, or posted directly to a
   sensitive account (revenue, reserves, suspense, intercompany, equity).
6. **Reversing / re-posting.** Entries reversed then re-posted with a different amount, or accruals
   not reversed in the following period (double-count risk).

## Interpretation rules (guardrails)

- Real entries only — read the JE lines from the ledger; state period, entity, currency (MMK).
  Never invent an amount or a preparer name to complete a flag.
- Out-of-balance is non-negotiable: report it as an error, not a "review item". A JE that doesn't
  balance means the ledger doesn't tie.
- A flag is a reason to look, not a verdict of fraud — present the rule tripped and the amount; let
  the reviewer judge. Fewer well-founded flags beat a long noisy list.
- Round + large + weekend + self-approved on the same entry compounds — rank by count-of-rules and
  amount, not any single signal.
- Flag data gaps (missing approver field, no description) as their own control exception.

## Output shape

- **Scan header:** period · entity/entities · # JEs reviewed · # flagged · # CRITICAL (out-of-balance).
- **Flagged table:** JE id · date · entity · account · amount (MMK) · preparer/approver · rules tripped · why-look.
- **So-what:** the one or two entries most likely to be a real misstatement, called out first.
- Hand off to `excel-workbook` for the full flagged register, `pdf-report` for the JE review memo,
  feed sign-off status to `month-end-close`.

## Worked example

> **User:** "Review the manual JEs for the May close at CH Retail."
>
> **147 JEs reviewed · 6 flagged · 1 CRITICAL.**
> - **CRITICAL:** JE-2288 out of balance by 100,000 MMK (Dr 12,400,000 / Cr 12,300,000) — ledger
>   doesn't tie, fix before TB lock.
> - JE-2301: **80,000,000 MMK, exact round number, posted Sunday 23:10, preparer = approver**, to
>   "Marketing accrual", no supporting description — 4 rules, review first.
> - 3 accruals from April not reversed in May → double-count risk.
> - **Action:** correct JE-2288, obtain support + independent approval for JE-2301, post the missing
>   reversals. All amounts MMK.

## Related

- `close-checklist` (skill) — JE review is a standard control on the completeness/cutoff checklist.
- `balance-sheet-review` (skill) — where a suspicious entry's account balance gets tested.
- `month-end-close` (skill) — JE sign-off gates TB lock.
