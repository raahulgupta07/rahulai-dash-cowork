---
name: cash-position
when: on_intent
description: Report City Holdings' daily/weekly cash position across all banks and entities — total balances split into available vs restricted, idle cash by bank, and pooling/sweep opportunity to a header account. Treasury/cash tool. Pick this when someone asks "how much cash do we have", "cash by bank", "available vs restricted", or "what can we sweep".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about the current cash position / cash by bank or entity / available vs
  restricted cash / idle balances / sweep or cash pooling, as of a date. Needs per-account bank balances
  with entity, currency, and any restriction/pledge flags (MMK). Produces a consolidated position table,
  available-cash total, and a sweep recommendation.
---

# cash-position

Cash position is the single most-asked treasury number: how much money does the group actually have right
now, and how much of it can it *use*. City Holdings runs many bank accounts across City Mart, City Care,
Pahtama and the holding entity — cash sits idle in one bank while another pays overdraft interest. This
skill consolidates every account into one as-of picture, separates usable from locked cash, and finds the
sweep.

## The method
1. **Consolidate.** Sum balances per account, grouped by entity and by bank, as of the stated date.
   `Total cash = Σ account balances` (convert non-MMK at a stated rate).
2. **Available vs restricted.** `Available = Total − Restricted`, where restricted = pledged/escrow/
   margin/blocked and minimum operating balances a bank requires. Only Available funds decisions.
3. **Idle-cash scan.** Flag accounts holding well above their operating need while another entity carries
   short-term debt — that spread is avoidable interest.
4. **Sweep / pool.** `Sweepable = Σ(available − local minimum)` that could concentrate to the header
   account. Net the group: `Net cash = cash − short-term debt` (the true position, not gross balances).
5. **Compare** to prior day/week to catch an unexplained swing (a large unreconciled movement → route to
   `bank-reconciliation`).

## Interpretation rules (guardrails)
- Real numbers only, as of a stated date/time; balances move, so timestamp the position.
- **Available ≠ total** — never present gross cash as spendable; restricted balances stay excluded from
  any sweep or funding decision.
- Currency = MMK; show FX balances in original currency AND MMK-equivalent at a stated rate.
- **Net against debt** — 10bn cash with 8bn overdraft is a 2bn net position; report both gross and net.
- Keep the minimum operating balance per account before calling anything sweepable.
- Never invent a balance for an account that didn't report; show it as stale/missing, not zero.

## Output shape
- A position table: entity × bank × (balance, currency, available, restricted) with a group total row.
- KPI tiles: total cash, available cash, restricted cash, net cash (after short-term debt), sweepable amount.
- A bar of cash by bank/entity; a small available-vs-restricted split.
- For a file, hand off to `excel-workbook` (bank position sheet) or `pdf-report` / `dashboard-pro`.

## Worked example
> **"What's our cash position and what can we sweep?"** As of today the group holds 11.6bn MMK across 14
> accounts; 2.1bn is restricted (LC margin at KBZ + a pledged fixed deposit) → 9.5bn available. Pahtama
> distribution sits on 3.4bn idle while City Care runs a 1.5bn overdraft at 13% — that's ~0.2bn/yr of
> avoidable interest. **Decision:** sweep 1.5bn from Pahtama to clear City Care's overdraft and pool the
> rest to the header account, leaving each entity its operating minimum. Feed available cash into
> `liquidity-forecast` as the opening balance.

## Related
- `liquidity-forecast` — consumes available cash as the week-1 opening balance.
- `bank-reconciliation` — explains an unexpected balance swing before you trust the position.
- `fx-exposure` — for the multi-currency balances, the net-position and rate risk.
