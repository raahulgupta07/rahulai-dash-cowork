---
name: intercompany-reconciliation
when: on_intent
description: Match intercompany balances and transactions across City Holdings companies for the controllership close — pair each entity's due-to/due-from with its counterparty, flag mismatches, and quantify what must eliminate on consolidation. The "do the sister companies agree, and what won't eliminate" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to reconcile intercompany (IC) balances/transactions, match
  due-to/due-from across group companies, find IC mismatches, or check what will/won't eliminate
  on consolidation. Needs each entity's IC ledger by counterparty (balances + transactions);
  produces a matched IC matrix with the netted mismatches to investigate before elimination.
---

# intercompany-reconciliation

Inside a group, every intercompany balance is booked twice — Company A's "due from B" must equal
Company B's "due to A". On consolidation these mirror pairs eliminate to zero. When they don't
agree (one side booked a sale the other hasn't received, a payment in transit, an FX difference,
a wrong counterparty code), the mismatch survives elimination and distorts the consolidated
result. This skill pairs every IC balance across City Holdings' companies, quantifies each
mismatch, and hands the controller the exact differences to clear before the group closes.
Accuracy matters because an unmatched IC balance is a real hole in the consolidated statements.

## The method

1. **Build the IC matrix.** For each ordered pair (A→B), pull A's balance/transactions *with* B and
   B's *with* A, same period, same reporting currency (MMK; translate first if booked in local).
2. **Match the mirror.** For each pair: `mismatch = A_due_from_B − B_due_to_A`. A perfect pair nets
   to 0. Do the same at transaction level where balances don't match, to locate the item.
3. **Classify each mismatch.** Timing (goods/cash in transit — real, will clear), FX (booked at
   different rates — reconcile the rate), coding (booked to wrong counterparty), or genuine
   one-sided entry (error/omission). Only timing is benign; the rest need a fix.
4. **Quantify the elimination gap.** Sum the absolute unmatched amounts — this is what will *not*
   eliminate cleanly on consolidation and either needs an adjustment or a top-side elimination entry.
5. **Age the open IC items.** Old unmatched IC (> 60 days) is a stale control exception — chase or
   write off with both entities' agreement, never one-sided.

## Interpretation rules (guardrails)

- Real numbers only — read both sides from the actual IC ledgers; state period, the two entities,
  and currency (MMK). Translate foreign-currency IC to a common currency before matching, and treat
  the rate difference as its own line, not a plug.
- Mirror pairs must net to zero: `A_due_from_B = B_due_to_A`. Any residual is a finding — never
  eliminate a mismatched pair by forcing one side to the other.
- The elimination is two-sided by definition: a fix agreed by only one entity re-opens the mismatch.
  Report which side is wrong, not just that they differ.
- Distinguish timing (self-clearing) from error (won't clear) — don't wave through a one-sided entry
  as "in transit" without a matching item on the other side.
- Flag data gaps (one entity's IC ledger not closed) and never fabricate the counterparty balance.

## Output shape

- **IC matrix:** rows = entities, cols = counterparties, cells = netted mismatch (MMK), 0 = matched.
- **Mismatch table:** pair · A side · B side · difference · cause (timing/FX/coding/error) · age · owner.
- **Elimination gap:** total unmatched that won't eliminate, and the adjustment needed.
- Hand off to `pnl-consolidation` for the elimination entries, `excel-workbook` for the IC pack,
  `pdf-report` for the IC status memo; feed match status to `month-end-close` (gates consolidation).

## Worked example

> **User:** "Reconcile intercompany between CH Trading and CH Retail for June."
>
> **Not matched — 1 mismatch, 22,000,000 MMK elimination gap.**
> - CH Trading "due from CH Retail" 350,000,000 vs CH Retail "due to CH Trading" 328,000,000 →
>   **difference 22,000,000**.
> - Cause: CH Trading booked a June-30 IC sale (22,000,000) that CH Retail records as July goods-in-
>   transit → timing, but it straddles the cut-off, so it will NOT eliminate in June.
> - No aged (> 60d) IC items on this pair.
> - **Action:** accrue the in-transit receipt in CH Retail at June cut-off so both sides net to zero,
>   then the pair eliminates cleanly. All amounts MMK.

## Related

- `account-reconciliation` (skill) — same tie-out discipline for GL-to-source.
- `pnl-consolidation` (skill) — consumes the matched IC to post eliminations.
- `month-end-close` (skill) — IC match is the gate before group consolidation.
