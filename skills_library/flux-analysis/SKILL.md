---
name: flux-analysis
when: on_intent
description: FP&A flux (variance narrative) analysis for City Holdings — for a month or quarter, compare actual vs budget vs prior period, decompose the change into its parts, and write the story of WHY each line moved. Pick this when someone asks "explain the movement", "why is this month up/down", "walk me through the variance", or "flux the P&L".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to explain a period's movement — actual vs budget AND vs prior (month/quarter/year),
  with a written driver narrative, for a company/segment/P&L line. Needs actuals, budget and prior-period figures on
  shared company + account + period keys (MMK), ideally with volume/price/mix components. Produces a decomposed
  variance table plus a plain-language flux commentary per material line.
---

# flux-analysis

Close isn't done when the numbers tie — it's done when someone can explain them. Flux analysis takes each material
P&L line for a City Holdings company, measures its move against both budget and last period, breaks the move into WHY
(volume, price, mix, cost, one-offs), and writes the sentence a CFO can read to the board. It turns "revenue down 6%"
into "revenue down 1.2bn MMK, of which −900m is fewer pharmacy scripts after the Yangon store closure and −300m is basket softening".

## The method
1. **Set the three comparators.** For each line: Actual, Budget, Prior (prior month/quarter, or prior-year same period).
   Compute Actual−Budget and Actual−Prior in MMK and %.
2. **Filter to material lines.** Keep lines past a threshold (e.g. |Δ| ≥ a MMK floor AND |%| ≥ 5%) so the narrative
   covers the movers, not every immaterial account.
3. **Decompose the change.** Split each revenue move into volume × price × mix: `vol effect = Δunits × prior price`,
   `price effect = Δprice × prior units`, `mix effect = residual`. Split cost moves into rate vs volume. Isolate one-offs
   (a settlement, a write-off) as their own line — never smear them into run-rate.
4. **Attribute to a driver.** Tie each decomposed piece to a real cause from the data (a store closure, a promo, a price
   change, FX on imported COGS) — not a guess.
5. **Write the flux sentence per line.** "<Line> <up/down> <MMK> (<%>) vs budget, driven by <driver1 MMK> and <driver2 MMK>;
   vs prior it is <direction> mainly on <driver>." State whether it's timing (reverses) or run-rate (persists).

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a driver split. State period & currency (MMK), and always show BOTH
  comparators (budget AND prior) — one alone hides whether a beat is real or just a soft prior.
- **Get the sign right by line type** — for cost lines Actual > Budget is unfavourable; for revenue it's favourable.
- **Decomposition must reconcile:** volume + price + mix + one-offs = the total variance, to the MMK. If it doesn't tie, say so.
- Separate timing from run-rate explicitly — a phasing shift that reverses next month is not a performance story.
- Don't narrate immaterial lines; a 400% move on a 3m MMK account is noise next to a 4% miss on 8bn.

## Output shape
- A flux table per company: line × (Actual, Budget, Prior, Var-Bud MMK/%, Var-Prior MMK/%, decomposition).
- A written commentary block: one flux sentence per material line, movers first, timing vs run-rate flagged.
- KPI tiles: total favourable/unfavourable vs budget, count of material lines, largest single driver.
- For a file, hand off to `docx-report`/`pdf-report` for the written flux pack or `excel-workbook` for the variance model.

## Worked example
> **"Flux City Care pharmacy gross profit for Q2."** GP 3.10bn MMK vs budget 3.44bn (−340m, −9.9% unfavourable); vs Q1
> 3.28bn (−180m). Decomposition: script volume −220m (Yangon branch closed mid-quarter), OTC basket price +90m, product mix
> −140m (shift to lower-margin generics), one-off supplier rebate reversal −70m. **Story:** the miss is ~65% the branch
> closure (run-rate, persists) and ~20% mix; the rebate is a one-off that won't repeat. **Decision:** reset the H2 forecast
> for the lost branch and protect margin on the generics mix — size the mix effect with `margin-bridge`.

## Related
- `budget-vs-actual` — the underlying variance table this narrates.
- `margin-bridge` — decompose a gross-margin move into price/cost/mix in detail.
- `management-reporting-pack` — the flux commentary feeds the monthly pack's narrative.
