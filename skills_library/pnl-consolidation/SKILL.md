---
name: pnl-consolidation
when: on_intent
description: Build a group or per-company profit-and-loss statement for City Holdings — roll revenue, COGS, gross margin, opex and EBITDA up across the group's companies (City Mart, Ocean, Seasons, Pahtama, City Properties …) with intercompany eliminated. Pick this when someone asks for "the group P&L", "consolidated results", or a company's income statement.
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks for a P&L / income statement / consolidated results / EBITDA
  / gross margin by company or for the group. Needs a ledger or transaction table with company,
  account/line-item, period and amount (MMK). Produces a structured P&L (per-company columns +
  a group total column) down to EBITDA, with intercompany removed.
---

# pnl-consolidation

City Holdings is many legal entities across retail, F&B, distribution and property. Leadership reads
performance as ONE group but manages it per company, so the core job is a P&L that shows each company
AND a clean consolidated total — not a naive sum that double-counts intercompany sales (e.g. Pahtama
distributing to City Mart).

## The method
1. **Map accounts to P&L lines.** Group the ledger's account/line-item into the standard ladder:
   Revenue → COGS → Gross Profit → Operating Expenses (by opex category) → EBITDA. Use the metrics
   catalog / semantic layer definitions if they exist; do not re-invent line logic.
2. **Aggregate by company × period.** `SUM(amount)` grouped by `company`, `pnl_line`, `period`.
   Keep sign conventions consistent (revenue positive, costs negative or explicitly subtracted).
3. **Eliminate intercompany.** Exclude rows flagged intercompany (counterparty is another group
   company) BEFORE consolidating, or the group revenue and COGS both inflate. State the elimination.
4. **Compute derived lines:** Gross Profit = Revenue − COGS; Gross Margin % = Gross Profit / Revenue;
   EBITDA = Gross Profit − Operating Opex (exclude depreciation, amortisation, interest, tax).
5. **Consolidate.** Sum the per-company (post-elimination) lines into a Group column; recompute
   margins at the group level from the group revenue/COGS — never average the per-company percentages.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; never fill a missing company or period with an estimate.
- **Margin % is a weighted ratio, not an average:** group gross margin = Σ gross profit / Σ revenue.
- **Eliminate intercompany before totalling** — a group total that exceeds the sum of external
  customer revenue is a red flag.
- Keep each company in its **own currency check** — everything reported in MMK; if any entity books
  in USD, convert at the stated rate and note it.
- A P&L line with zero rows for a company = "no activity / not mapped", label it, don't imply 0 sales.
- State the **period definition** (calendar month, fiscal period, YTD) and that currency = MMK.

## Output shape
- A P&L table: rows = the line ladder (Revenue…EBITDA + margins), columns = each company + Group total.
- KPI tiles: Group Revenue, Group Gross Margin %, Group EBITDA and EBITDA margin, plus prior-period delta.
- When the user wants a file, hand off to `excel-workbook` for a formatted financial model (one sheet
  per company + a consolidated sheet), or `pdf-report`/`docx-report` for a board-ready written statement.

## Worked example
> **"Show me the H1 group P&L."** Retail (City Mart + Ocean) revenue 182.4bn MMK, COGS 139.0bn →
> gross margin 23.8%. Distribution (Pahtama + Premium) revenue 96.1bn, but 14.3bn of that was sales
> INTO City Mart — eliminated. Post-elimination group revenue 264.2bn MMK, group gross margin 22.1%
> (weighted, lower than retail alone because distribution runs thinner), group EBITDA 18.7bn (7.1%).
> **Decision:** distribution's thin margin is dragging the blended number — flag it for a margin-bridge.

## Related
- `margin-bridge` — decompose the gross-margin change this P&L surfaces.
- `budget-vs-actual` — compare these consolidated actuals against plan.
- `excel-workbook` / `pdf-report` — turn the P&L into a delivered financial model or statement.
