---
name: financial-statement-prep
when: on_intent
description: Assemble the P&L, balance sheet, and cash flow statement from the trial balance for the controllership close at City Holdings — map GL accounts to statement lines, subtotal, and prove the statements tie. The "turn a locked TB into signed financial statements" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to prepare/produce financial statements, build the P&L or balance
  sheet or cash flow from the trial balance, map accounts to statement lines, or check the
  statements tie. Needs the (locked) trial balance + the account→statement-line mapping;
  produces the three statements with subtotals and the tie checks that must all pass.
---

# financial-statement-prep

Financial statements are the trial balance re-expressed through a mapping: every GL account rolls
to exactly one statement line, lines subtotal into the P&L, balance sheet, and cash flow, and a
set of ties must hold or the statements are wrong. For City Holdings this runs per entity and
feeds consolidation. The work is disciplined mapping and arithmetic, not judgement — but the ties
are unforgiving: assets must equal liabilities plus equity, net profit must flow to retained
earnings, and cash flow must reconcile to the movement in the cash balance. Accuracy matters
because a mapped-wrong or unmapped account silently throws the whole statement out.

## The method

1. **Take the locked TB.** Confirm the trial balance is final (`Σ debits = Σ credits`) for the
   period/entity/currency (MMK). An unlocked or out-of-balance TB is not statement-ready.
2. **Map every account.** Apply the account→statement-line map (revenue, COGS, opex, other
   income/expense → P&L; assets, liabilities, equity → BS). Every account maps to one line;
   report any **unmapped account** — it must not silently drop.
3. **Build the P&L.** Revenue − COGS = gross profit; − opex = operating profit (EBIT); ± net
   finance/other = profit before tax; − tax = net profit.
4. **Build the balance sheet.** Assets (current + non-current), liabilities (current + non-current),
   equity (incl. current-period retained earnings = opening RE + net profit − dividends).
5. **Build cash flow.** Indirect method: net profit → add back non-cash (depreciation, provisions)
   → working-capital movements (Δ receivables/inventory/payables) = operating cash; investing;
   financing → net movement in cash.
6. **Run the ties (all must pass):** `Assets = Liabilities + Equity`; `P&L net profit = the profit
   in the equity roll`; `cash-flow net movement = closing cash − opening cash`.

## Interpretation rules (guardrails)

- Real numbers only — statements are built from the actual TB. State period, entity, and currency
  (MMK); foreign subsidiaries are translated (P&L at average rate, BS at closing rate, difference
  to a translation reserve) before consolidation, not plugged.
- The ties are hard gates: if `Assets ≠ Liabilities + Equity`, the balance sheet does NOT balance —
  report the imbalance and stop; never force it with a plug.
- No unmapped accounts: a GL account with no statement line is a defect, not a rounding item —
  surface it by name.
- Flag data gaps (TB not locked, mapping missing an account) rather than fabricating a line total.

## Output shape

- **Statements:** P&L (to net profit), balance sheet (to A = L + E), cash flow (to net cash movement),
  each with subtotals and prior-period comparative where available.
- **Tie panel:** the three ties, each PASS/FAIL with the difference if any.
- **Mapping exceptions:** unmapped accounts and where they landed.
- Hand off to `pnl-consolidation` for the group roll-up, `excel-workbook` for the statement pack,
  `pdf-report` for the signed statements, `dashboard-pro` for the results view.

## Worked example

> **User:** "Prepare CH Trading's statements for the June TB."
>
> **Statements built — all three ties PASS.**
> - P&L: revenue 4,200,000,000 − COGS 2,940,000,000 = GP 1,260,000,000 (30.0%); − opex 720,000,000 =
>   EBIT 540,000,000; − tax 135,000,000 = **net profit 405,000,000 MMK**.
> - BS: assets 6,850,000,000 = liabilities 3,100,000,000 + equity 3,750,000,000 ✓ (equity includes the
>   405,000,000 net profit in retained earnings).
> - Cash flow: net movement +180,000,000 = closing cash 620,000,000 − opening 440,000,000 ✓.
> - 1 mapping exception: account "Sundry 9999" unmapped (2,100,000) → parked to other income, confirm.
> - All amounts MMK.

## Related

- `pnl-consolidation` (skill) — rolls these entity statements to the City Holdings group.
- `balance-sheet-review` (skill) — reviews the BS lines this produces before sign-off.
- `close-checklist` (skill) — statement prep + ties are checklist gates before publish.
