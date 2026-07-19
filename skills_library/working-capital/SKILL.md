---
name: working-capital
when: on_intent
description: Measure City Holdings' working capital — DSO, DPO, DIO and the cash-conversion cycle — plus receivables and payables ageing and inventory days, by company. Pick this when someone asks "how long is cash tied up", "receivables ageing", "inventory days", or "cash-conversion cycle".
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks about working capital / cash-conversion cycle / DSO / DPO / DIO /
  receivables or payables ageing / inventory days, for a company or the group. Needs receivables and
  payables with invoice + due dates, inventory balances, and the period's revenue and COGS (MMK).
  Produces the three days-ratios, the cash-conversion cycle, and ageing buckets.
---

# working-capital

Working capital is cash frozen inside the business — in unpaid customer invoices (City Care wholesale),
in stock on City Mart shelves and in Pahtama warehouses, net of what the group still owes suppliers.
For a retail/distribution group this is often the single largest lever on cash. This skill quantifies
how many days cash is tied up and where the ageing risk sits.

## The method
1. **DSO — days sales outstanding.** `Accounts Receivable / Revenue × days-in-period`. Cash owed BY
   customers, in days of sales. Use average AR (opening+closing)/2 when balances swing.
2. **DIO — days inventory outstanding.** `Inventory / COGS × days-in-period`. How long stock sits
   before it sells. Use COGS (cost basis), not revenue, or DIO is understated.
3. **DPO — days payable outstanding.** `Accounts Payable / COGS (or purchases) × days`. How long the
   group takes to pay suppliers — a source of financing, so higher is cash-favourable (within terms).
4. **Cash-conversion cycle:** CCC = DSO + DIO − DPO. Days between paying for stock and collecting from
   the customer; lower (even negative) frees cash.
5. **Ageing.** Bucket AR and AP by days past due (Current / 1–30 / 31–60 / 61–90 / 90+). The 90+
   receivables bucket is the collection-risk / provisioning signal.
6. **Compare** by company and vs prior period — a rising CCC quietly consumes the cash the
   `cashflow-forecast` then has to fund.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; use consistent period-day counts (30/90/365) and state which.
- **DIO and DPO use COGS/purchases, DSO uses revenue** — mixing the bases makes the ratios meaningless.
- **Use average balances** for volatile AR/AP/inventory, not a single snapshot that may be a spike.
- **DPO is favourable up to terms, then a risk** — high DPO from late-paying suppliers ≠ good negotiation.
- Ageing buckets must **reconcile to the total AR/AP balance**; 90+ AR flags provision/write-off review.
- Report each company separately then the group; state currency = MMK and the period.

## Output shape
- A ratios table: company × (DSO, DIO, DPO, CCC) with prior-period delta and a group row.
- Ageing tables for AR and AP with bucket totals and the 90+ share highlighted.
- KPI tiles: group CCC (days), DSO/DIO/DPO, MMK of cash that a 1-day CCC change is worth.
- For a file, hand off to `excel-workbook` (working-capital model + ageing schedules) or
  `pdf-report`/`docx-report`.

## Worked example
> **"What's our cash-conversion cycle by company?"** City Mart: DSO 8 (mostly cash retail), DIO 46,
> DPO 52 → CCC 2 days (near cash-neutral, healthy). City Care wholesale: DSO 61, DIO 38, DPO 40 →
> CCC 59 days, and 22% of its receivables are 90+ past due. **Decision:** the group's cash is trapped in
> City Care's slow wholesale collections, not in retail — tighten credit terms and provision the 90+
> bucket; each day of DSO cut there frees ~180m MMK. Feed the CCC into `cashflow-forecast`.

## Related
- `cashflow-forecast` — consumes these days-ratios to phase collections and payments.
- `cogs-analysis` — the COGS/inventory basis behind DIO and DPO.
- `excel-workbook` / `pdf-report` — deliver the working-capital model or memo.
