---
name: management-reporting-pack
when: on_intent
description: FP&A monthly management pack for City Holdings — assemble the board-ready pack: KPI summary, P&L vs budget, cash position, and written commentary, per company and consolidated. Pick this when someone asks "build the month-end pack", "the board deck numbers", "the management report", or "the monthly reporting pack".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to assemble the monthly/quarterly management or board pack — KPI summary + P&L vs
  budget + cash + commentary, per company and group. Needs actuals, budget, prior-year P&L, cash balances and the
  key operating KPIs on shared company + period keys (MMK). Produces a structured multi-section pack (tiles, P&L
  table, cash view, narrative) ready to hand to a document builder.
---

# management-reporting-pack

The monthly pack is how City Holdings' board sees the whole group on two pages: are we on plan, how much cash do we
have, and what changed. It stitches together the KPI headline, the P&L against budget, the cash position, and the
commentary into one consistent story for eight companies across retail, pharmacy, F&B, distribution and property — so
the audit committee reads one narrative, not eight disconnected spreadsheets.

## The method
1. **KPI summary first.** Pull the group headline tiles: revenue, gross margin %, EBITDA, EBITDA %, net cash — each with
   Actual vs Budget vs Prior-Year and a RAG (red/amber/green) status vs plan.
2. **P&L vs budget.** Build the consolidated P&L (revenue → COGS → gross profit → opex → EBITDA → PBT) with columns
   Actual | Budget | Var MMK | Var % | Prior-Year, then the same per company. Recompute % from summed lines, don't average.
3. **Cash position.** Opening cash, net movement (operating/investing/financing), closing cash, and headroom vs facility.
   Flag any company below its minimum cash buffer.
4. **Commentary.** For each material variance, one sentence of WHY (lean on `flux-analysis`); keep it to the movers.
   Lead with the group story, then company exceptions only.
5. **Consistency check.** KPI tiles must tie to the P&L; segment sum must tie to consolidated; cash close must tie to the
   balance sheet if one is present. State the period and as-of date on every section.

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a KPI or a cash balance. State period & currency (MMK) and the as-of date.
- **Everything must reconcile:** tiles ↔ P&L ↔ segment roll-up ↔ cash. A pack that doesn't tie loses the room instantly.
- Get variance signs right per line type (cost over-budget = unfavourable, revenue over = favourable); RAG on that basis.
- Commentary covers only material movers — the pack is a summary, not a data dump; push detail to appendices.
- Distinguish reported vs adjusted (one-offs) EBITDA if one-offs are material, and label which the RAG is on.

## Output shape
- KPI tile row: revenue, gross margin %, EBITDA, net cash — each Actual/Budget/PY + RAG.
- Consolidated P&L vs budget table + per-company breakouts.
- Cash section: opening → movement → closing + headroom, exceptions flagged.
- Commentary block: group story + material company exceptions, movers first.
- For a file, hand off to `pdf-report`/`docx-report` for the board pack or `dashboard-pro` for the live KPI board; `excel-workbook` for the P&L model.

## Worked example
> **"Build the June management pack."** Group revenue 68.4bn MMK vs budget 66.0bn (+3.6%, green); gross margin 24.1% vs
> 24.8% budget (amber, −0.7pt on pharmacy generics mix); EBITDA 7.9bn vs 8.3bn (−4.8%, amber); net cash 12.1bn, headroom
> 4.0bn (green). Company exceptions: City Care −340m GP (branch closure), Seasons +11% revenue (new outlets). Cash: closing
> 12.1bn, all companies above buffer except Premium distribution (thin, watch). **Decision:** headline is on-revenue but
> margin-soft; the board narrative leads on the generics-mix margin drag and the Premium cash buffer, both carried into next
> month's actions. Numbers reconciled tiles↔P&L↔cash.

## Related
- `flux-analysis` — supplies the WHY behind each variance in the commentary.
- `pnl-consolidation` — the consolidated actuals the P&L section is built on.
- `cashflow-forecast` — feeds the cash section and headroom view.
