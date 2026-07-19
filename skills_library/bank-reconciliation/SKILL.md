---
name: bank-reconciliation
when: on_intent
description: Reconcile a bank statement to the book cash ledger for a City Holdings entity — match cleared items, list outstanding deposits and unpresented cheques, surface unexplained and aged-unreconciled differences. Treasury/cash tool. Pick this when someone asks "reconcile the bank", "why doesn't cash match the statement", "outstanding cheques", or "unreconciled items".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to reconcile bank vs book cash / explain a bank-vs-ledger difference /
  list outstanding or unpresented items / find aged unreconciled entries, for an account and period.
  Needs the bank statement lines and the book cash-ledger lines (date, amount, reference) in MMK.
  Produces a reconciliation bridge from statement balance to book balance and an aged exceptions list.
---

# bank-reconciliation

A cash balance you cannot reconcile to the bank is a balance you cannot trust. Timing gaps (a cheque
issued but not yet presented, a deposit in transit) and true errors (a missed fee, a duplicate, fraud)
both show up as a bank-vs-book difference. This skill matches the two sides for a City Holdings entity,
explains every unit of the gap, and flags items ageing past the point where they should have cleared.

## The method
1. **Match cleared items.** Pair statement lines to ledger lines by amount + date + reference. Matched
   items net to zero and drop out of the reconciliation.
2. **Build the bridge.** `Adjusted bank balance = Statement balance + deposits-in-transit − unpresented
   cheques`; `Adjusted book balance = Book balance + bank credits not booked − bank charges/fees not
   booked`. The two adjusted balances must be equal.
3. **Reconciling difference.** `Difference = Adjusted bank − Adjusted book`. A non-zero residual after all
   timing items = a real error to investigate (missing entry, wrong amount, duplicate).
4. **Age the open items.** Bucket unmatched items by days outstanding (0–7 / 8–30 / 31–90 / 90+). A cheque
   unpresented 90+ days or a stale deposit-in-transit is a red flag (void/re-issue, possible loss).
5. **Repeat by account** and roll a group summary of total unreconciled and the oldest open item.

## Interpretation rules (guardrails)
- Real numbers only; every reconciling item is a dated line, not an estimate. State the account + period.
- **Timing vs error** — separate legitimate in-transit timing items from true differences; only the
  residual after timing is a problem.
- The reconciliation is not done until **adjusted bank = adjusted book**; a leftover "plug" is an
  unexplained difference, never round it away.
- Currency = MMK per account; do not net different-currency accounts into one reconciliation.
- **Aged items escalate** — a 90+ day unpresented cheque or unexplained credit is an audit/fraud signal,
  not a rounding note.
- Never fabricate a matching entry to force the balance; an unmatched item stays on the exceptions list.

## Output shape
- A reconciliation bridge: statement balance → (+in-transit, −unpresented, ±unbooked) → book balance.
- An exceptions table: unmatched items with date, amount, side (bank/book), days-aged bucket.
- KPI tiles: total unreconciled MMK, count of open items, oldest item age, residual difference (target 0).
- For a file, hand off to `excel-workbook` (reconciliation schedule) or `pdf-report`.

## Worked example
> **"Why is City Mart's cash 42m below the bank?"** After matching, the bank shows 42m MMK more than the
> book: 60m of deposits in transit (weekend takings not yet credited) and 15m of unpresented supplier
> cheques bridge most of it — but a 3m residual remains, traced to a bank charge never booked plus a
> duplicated 1m receipt. Two cheques (total 8m) are 120+ days unpresented. **Decision:** book the 3m of
> adjustments, void and re-issue the stale cheques, and tighten the weekend-deposit cut-off. Adjusted book
> now equals adjusted bank.

## Related
- `cash-position` — the reconciled book balance is what the position report should show as available.
- `data-quality-audit` — when duplicate or missing ledger entries drive the difference.
- `excel-workbook` / `pdf-report` — deliver the reconciliation schedule.
