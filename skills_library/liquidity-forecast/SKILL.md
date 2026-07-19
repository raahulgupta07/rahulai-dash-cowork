---
name: liquidity-forecast
when: on_intent
description: Build City Holdings' short-term (13-week) rolling cash & liquidity forecast — phased operating inflows and outflows, opening/closing cash by week, and headroom against a minimum-cash buffer. Treasury/cash tool. Pick this when someone asks "will we run short of cash", "13-week cashflow", "liquidity runway", or "when do we breach the buffer".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about short-term liquidity / 13-week cash / cash runway / weekly
  inflows-outflows / minimum-cash buffer / when will cash run low, for a company or the group.
  Needs opening bank cash, dated expected receipts (AR collections), and dated disbursements
  (payables, payroll, tax, debt service, capex), in MMK. Produces a week-by-week cash roll with
  closing balance and buffer headroom.
---

# liquidity-forecast

Liquidity is survival, not accounting. A profitable City Holdings company can still miss payroll or a
supplier LC if cash lands late. This skill rolls the next 13 weeks of real cash movements to show, week
by week, whether the group stays above its minimum operating buffer — and exactly which week a shortfall
first appears, while there is still time to act (draw a facility, delay capex, accelerate collections).

## The method
1. **Opening cash.** Start from today's confirmed bank balance (available, not restricted) per entity,
   then roll forward week by week: `Closing_wk = Opening_wk + Inflows_wk − Outflows_wk`, and
   `Opening_(wk+1) = Closing_wk`.
2. **Phase the inflows.** Expected AR collections timed by due date and historical collection lag
   (DSO-implied), plus known non-operating receipts (loan draws, disposals). Do NOT book sales as cash —
   only expected *collections*.
3. **Phase the outflows.** AP payments by supplier terms, payroll (fixed weeks), tax remittances
   (CT/SGT/income-tax dates), debt service (interest + principal from `debt-schedule`), and committed capex.
4. **Buffer test.** Compare each week's closing cash to the minimum-cash buffer (policy floor, e.g. 4
   weeks of operating outflow). `Headroom_wk = Closing_wk − Buffer`. Negative = a funding gap.
5. **Scenario the risk.** Re-run with a collection-slip stress (e.g. shift 20% of receipts one week late)
   to see if a comfortable base case is actually fragile.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; every row is dated. State the forecast start week and horizon.
- **Cash, not accrual** — a receipt enters only when collected, an expense only when paid. Never treat
  revenue or an invoice as cash.
- Currency = MMK; if an entity settles in USD/THB, convert at a stated rate and flag FX timing risk
  (hand to `fx-exposure`), don't bury it.
- **Restricted cash is not available** — exclude blocked/pledged/escrow balances from the usable opening.
- Never fabricate a receipt or a balance to make the forecast clear the buffer; a real gap is the finding.
- Report each entity then the group; the group closing is the sum only after intra-group transfers.

## Output shape
- A 13-column week grid: Opening · Inflows · Outflows · Closing · Buffer · Headroom, per entity + group row.
- KPI tiles: weeks of runway, first breach week (if any), minimum closing cash and the week it occurs.
- A line chart of closing cash vs the buffer line; a stress-case overlay.
- For a file, hand off to `excel-workbook` (the 13-week model) or `pdf-report` / `dashboard-pro`.

## Worked example
> **"Will the group stay above buffer for the next quarter?"** Group opens at 8.4bn MMK. Base case holds
> above the 3.0bn buffer every week — but week 7 dips to 3.2bn because a City Care wholesale collection
> (1.9bn) and the quarterly income-tax remittance (1.4bn) land the same week. Under the 20%-collection-slip
> stress, week 7 closing falls to 2.6bn — a 0.4bn breach. **Decision:** pre-arrange a 1.0bn overdraft draw
> for weeks 6–8 or move the tax payment timing; don't wait for week 7. Feed debt service from `debt-schedule`.

## Related
- `cash-position` — the current opening balances (available vs restricted) this forecast rolls forward.
- `debt-schedule` — supplies the interest + principal outflows in the disbursement rows.
- `cashflow-forecast` — the longer-horizon accrual-based cash view; this is the short-term treasury lens.
