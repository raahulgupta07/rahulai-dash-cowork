---
name: cashflow-forecast
when: on_intent
description: Project City Holdings cash inflows and outflows over a weekly or monthly horizon — operating receipts, supplier and payroll payments, working-capital swings — to a closing-cash and runway view. Pick this when someone asks "will we have enough cash", "cash forecast", "runway", or "cash position next quarter".
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks to project cash / liquidity / runway / a cash-flow forecast by week or
  month, for a company or the group. Needs receivables & payables with due dates (or DSO/DPO to phase
  them), a payroll/opex schedule, opening cash, and known one-offs (capex, loan repayments, tax). All
  MMK. Produces a period-by-period cash bridge (opening → inflows − outflows → closing) + runway.
---

# cashflow-forecast

Profit is not cash. A City Holdings company can be profitable and still miss a payroll if Pahtama's
supplier terms and City Mart's receipts fall in the wrong weeks. This skill phases the actual cash
movements over the horizon so treasury sees the trough BEFORE it happens and can act — draw a facility,
delay capex, or chase receivables.

## The method
1. **Set opening cash and horizon.** Start from today's confirmed bank balance; build a weekly grid
   (13 weeks is the treasury standard) or monthly for a longer view.
2. **Phase inflows.** Collections from receivables by due date (or expected date = invoice + DSO); add
   forecast new sales × collection profile. Keep confirmed (contracted/AR) separate from forecast.
3. **Phase outflows.** Supplier payments from payables by due date (or invoice + DPO), payroll on its
   cycle, rent/utilities/opex on schedule, plus dated one-offs: capex, loan principal + interest, tax,
   dividends.
4. **Build the bridge per period:** Closing = Opening + Inflows − Outflows; the closing feeds the next
   period's opening. Track the running minimum (the cash trough) and the date it occurs.
5. **Runway & headroom.** If cash-negative on a facility, runway = periods until cash < minimum
   operating buffer / covenant floor. Show headroom vs any committed facility limit.
6. **Sensitise** the shaky inputs (collections slip +2 weeks, a large receipt slips) as a downside line
   — a single-line forecast hides the risk.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; clearly split **confirmed vs forecast** cash — never present
  a modelled receipt as banked.
- **Cash timing ≠ P&L recognition** — phase on payment/collection dates, not accrual dates.
- Carry an explicit **minimum operating buffer** (payroll + critical suppliers) as the floor runway is
  measured against; hitting zero is not the trigger.
- **Don't smooth lumpy items** — tax, capex and loan repayments land in one period; averaging them
  hides the trough.
- State the horizon, granularity, opening balance date, and that currency = MMK.

## Output shape
- A cash bridge table: period × (Opening, Inflows detail, Outflows detail, Net, Closing), with the
  trough period and minimum balance highlighted.
- KPI tiles: minimum cash + date, closing cash at horizon end, runway (weeks/months), facility headroom.
- A base vs downside line so the risk is visible.
- For a file, hand off to `excel-workbook` (a live cash model with input assumptions) or
  `pdf-report`/`docx-report` for a treasury memo.

## Worked example
> **"13-week cash forecast for the retail group."** Opening 8.4bn MMK. Weekly receipts ~6.1bn, supplier
> + payroll outflows ~5.9bn, but Week 6 carries a 3.2bn quarterly tax payment and Week 9 a 2.0bn loan
> repayment. Bridge shows the trough at Week 9: closing 1.1bn MMK — below the 2.5bn payroll buffer.
> Downside (collections slip 2 weeks) turns Week 9 negative. **Decision:** pre-arrange a 2bn facility
> draw for Weeks 8–10 or pull Week 9 capex; don't wait for the trough.

## Related
- `working-capital` — the DSO/DPO/DIO that drive the collection/payment timing here.
- `budget-vs-actual` — reconcile forecast outflows to plan.
- `excel-workbook` / `pdf-report` — deliver the cash model or treasury memo.
