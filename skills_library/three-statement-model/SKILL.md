---
name: three-statement-model
when: on_intent
description: FP&A three-statement model for City Holdings — build a linked P&L, balance sheet and cash flow driven by shared assumptions, with the integrity checks that prove it ties (balance sheet balances, cash flow reconciles). Pick this when someone asks "build the three-statement model", "link the P&L to cash and balance sheet", or "model the full financials".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks for a fully-linked three-statement model (P&L + balance sheet + cash flow) driven by
  drivers/assumptions, per company or consolidated. Needs historical P&L, balance sheet and working-capital actuals,
  plus the forward assumptions (growth, margin, capex, working-capital days, financing) in MMK. Produces the three
  linked statements over the horizon with the balance and cash-tie checks.
---

# three-statement-model

The three-statement model is the backbone of FP&A: a P&L, a balance sheet and a cash flow that are LINKED, so one set
of assumptions flows through all three and cash is derived, never plugged. For City Holdings it turns a group plan into
the questions that actually matter — will we have the cash, will the balance sheet carry the capex, can we service the
debt — and its checks (the balance sheet balances, cash on the balance sheet equals cash from the cash flow) are what
make the numbers trustworthy rather than a set of disconnected tabs.

## The method
1. **Build the P&L from drivers.** Revenue → COGS → gross profit → opex → EBITDA → D&A → EBIT → interest → tax → net
   income. Drive it from `driver-based-planning`/`rolling-forecast`, not a growth plug.
2. **Build the balance sheet, linked.** Retained earnings roll: `RE_close = RE_open + net income − dividends`. Working
   capital from days assumptions: receivables = revenue × DSO/365, inventory = COGS × DIO/365, payables = COGS × DPO/365.
   PP&E roll: `PP&E_close = PP&E_open + capex − depreciation`. Debt from the financing schedule.
3. **Derive the cash flow (never plug cash).** CFO = net income + D&A − Δworking capital. CFI = −capex (+ disposals).
   CFF = Δdebt − dividends + equity. `closing cash = opening cash + CFO + CFI + CFF`.
4. **Feed cash back to the balance sheet.** The cash flow's closing cash IS the balance sheet cash line — this is the
   link that closes the loop; interest is computed on the resulting debt/cash (mind circularity — iterate or use opening balances).
5. **Run the integrity checks.** (a) Assets = Liabilities + Equity, every period, to the MMK. (b) Balance-sheet cash =
   cash-flow closing cash. (c) RE ties to cumulative net income less dividends. If any check breaks, the model is wrong — stop.

## Interpretation rules (guardrails)
- Real numbers only from query steps for the historical anchor; never invent an opening balance. State period & currency (MMK).
- **The balance sheet MUST balance every period** — a non-zero A − (L+E) is a broken link, not a rounding tolerance; find it.
- **Cash is derived, never typed** — if anyone plugs the cash line, the model is decoupled and worthless; cash comes only from the cash flow.
- Keep the working-capital days assumptions explicit and per company (retail DIO ≠ distribution DIO); don't use one group day-count.
- Handle the interest–cash circularity deliberately (opening-balance interest or iterative calc), and say which; don't let it silently error.
- Non-cash items (D&A, accruals) hit the P&L and balance sheet but are added back in CFO — check they don't leak into cash.

## Output shape
- Three linked statements over the horizon: P&L, balance sheet, cash flow, per company and/or consolidated.
- A checks panel: balance check (A − L − E = 0), cash-tie (BS cash = CF cash), RE-tie — each period, pass/fail.
- Key ratios off the model: net debt, gearing, DSO/DIO/DPO, interest cover.
- For a file, hand off to `excel-workbook` (the linked model with an assumptions tab and visible checks) or `pdf-report` for the write-up.

## Worked example
> **"Build a 3-statement model for the group next year."** P&L from the driver plan: revenue 820bn MMK, EBITDA 96bn, net
> income 61bn. Balance sheet: working capital at DSO 18 / DIO 46 / DPO 52 days releases ~4bn cash; PP&E rolls +38bn capex −22bn
> depreciation. Cash flow: CFO 79bn, CFI −38bn, CFF −24bn (dividend + debt repay) → closing cash 61.4bn. Checks: A − (L+E) =
> 0 all 12 months ✓, BS cash = CF closing cash ✓, RE ties ✓. Net debt falls to 34bn, gearing 0.28. **Decision:** the plan
> self-funds the capex and still de-levers — the model ties, so the board number is defensible; stress the capex and DSO in
> `what-if-scenario` before sign-off.

## Related
- `cashflow-forecast` — the cash-flow statement in standalone, shorter-horizon detail.
- `working-capital` — the DSO/DIO/DPO days assumptions that drive the balance sheet.
- `driver-based-planning` — supplies the P&L drivers that start the model.
