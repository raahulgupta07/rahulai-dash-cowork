---
name: board-pack
when: on_intent
description: Assemble the board finance pack for the City Holdings group — consolidated P&L, cash, KPI scorecard, variance commentary and outlook — the reporting/board deliverable the group CFO tables at each board meeting. Real numbers only, MMK, period-stated.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "prepare the board pack / board finance report / CFO board deck /
  monthly management pack / group results for the board". Data needed: group consolidated P&L, cash
  and net-debt, budget/prior-year comparatives, segment KPIs. Output: a structured board finance pack
  (numbers + commentary + outlook) ready to hand to deck-pro or pdf-report.
---

# board-pack

The board reads the finance pack to decide, not to admire. This skill assembles the City Holdings group
board finance section — one consolidated view across the operating companies (retail, consumer, distribution,
services) plus the commentary that turns the numbers into a decision. It matters at group level because the
board governs capital, dividends and risk off exactly these pages.

## The method

1. **Consolidate the P&L.** Group revenue, gross margin, EBITDA, PBT, net profit — each MMK, with three
   columns: actual · budget · prior year. Variance % = (actual − base) / base. Show margin as EBITDA/revenue.
2. **Cash + net debt.** Operating cash flow, capex, free cash flow, closing cash, net debt = total debt −
   cash, and leverage = net debt / EBITDA (annualised). State the covenant headroom if any.
3. **KPI scorecard.** 6–10 group KPIs (revenue growth %, EBITDA margin, ROCE = EBIT / capital employed,
   cash conversion = OCF / EBITDA, per-segment revenue), each with a RAG status vs target.
4. **Variance commentary.** For every material movement (> ±5% or > a MMK threshold), one line naming the
   driver — which company, which line, what happened. Cite the actual number, not "up materially".
5. **Outlook.** Full-year forecast vs budget, the 2–3 risks/opportunities that move it, and any board asks
   (approvals, capital, dividend).

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated.** Every figure carries its period ("FY25 9M to Jun-2026").
- **Commentary must cite the actual number** it explains — no "revenue grew strongly" without the MMK/%.
- **Never fabricate a line** you don't have; flag gaps as "not available" and estimates as "est.".
- **Variance needs a driver, not a restatement.** "EBITDA −8% as retail footfall fell 12%", not "EBITDA fell".
- **Consolidation eliminations shown**, not buried — inter-company sales must net to zero.

## Output shape

- **Cover KPI scorecard:** the 6–10 group KPIs, RAG vs target.
- **Consolidated P&L + cash table:** actual/budget/PY with variance %.
- **Commentary:** material movers, one line each, number-cited.
- **Outlook + asks:** FY forecast, risks, board decisions needed.
- Hand off to `deck-pro` (board deck) or `pdf-report` (tabled board pack); tables via `excel-workbook`.

## Worked example

> **City Holdings — Board Finance Pack, FY26 9M (to Jun-2026), MMK:**
> **Group revenue 412.6bn** (budget 430.0bn, −4.0%; PY 380.1bn, +8.6%). **EBITDA 61.9bn**, margin 15.0%
> (budget 15.8%). **Net debt 88.4bn**, leverage **1.4×** (covenant ≤ 3.0× — ample headroom).
> - **Retail −4.0% to budget** — footfall down 12% at 3 Yangon malls post-price rises; margin held via mix.
> - **Distribution +11% to PY** — new FMCG principal added 9.2bn revenue from Q2.
> **Outlook:** FY EBITDA re-forecast 82bn vs 86bn budget; kyat weakness the key downside on imported COGS.
> **Ask:** approve 14bn capex carry-forward for the Mandalay DC.

## Related

- `kpi-snapshot` (skill) — the scorecard tiles this rolls up.
- `mda-narrative` (skill) — the deeper written analysis that expands this commentary.
- `investor-deck` (skill) — the external cut of the same group results.
