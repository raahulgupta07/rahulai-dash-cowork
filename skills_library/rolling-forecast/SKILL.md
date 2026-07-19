---
name: rolling-forecast
when: on_intent
description: FP&A rolling forecast for City Holdings — maintain a continuous 12–18 month forecast that re-forecasts every period from run-rate, trend and seasonality instead of freezing at a fiscal-year budget. Pick this when someone asks "what's the latest forecast", "re-forecast the year", "where do we land", or "update the outlook".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to build/refresh a rolling forecast, re-forecast the outlook, or project
  the next 12–18 months by company/segment. Needs actuals to date (monthly revenue/cost by company) plus
  the current budget/plan for comparison (MMK, shared company + period keys). Produces a month-by-month
  forecast, forecast-vs-budget gap, and the re-forecast drivers.
---

# rolling-forecast

A fiscal-year budget goes stale the moment reality moves; a rolling forecast keeps City Holdings looking 12–18
months ahead at all times, re-based each closed month. For a group spanning retail (City Mart, Ocean), pharmacy
(City Care), F&B (Seasons), distribution (Pahtama, Premium) and property, that means the board always sees a
current landing point per company, not a stale annual number nobody believes by Q2.

## The method
1. **Fix the horizon and the anchor.** Roll forward N months (default 12, use 18 for capex-heavy property). Anchor
   on the last CLOSED month of actuals — everything before it is fact, everything after is forecast.
2. **Compute the run-rate.** Base run-rate = trailing 3-month average of actuals (use 6 for volatile F&B),
   annualised as `run_rate_month = avg(last 3 actual months)`. This is the "no-change" spine.
3. **Layer trend.** Fit a simple growth slope on trailing 12 months: `trend% = (last 3mo avg / prior 3mo avg) − 1`,
   applied monthly. Cap absurd slopes (a new store's ramp is not the group trend).
4. **Layer seasonality.** Seasonal index per month = `avg(month across prior years) / avg(all months)`; multiply the
   trended run-rate by the index. Thingyan (Apr) and year-end festive lift retail/F&B; pharmacy is flatter.
5. **Forecast = run_rate × (1+trend)^k × seasonal_index[m]** for each future month k. Sum to full-year landing.
6. **Compare to budget and to prior forecast.** Gap to budget = Forecast − Budget; forecast revision = this
   forecast − last period's forecast (the "why did the outlook move" number).

## Interpretation rules (guardrails)
- Real numbers only from query steps; never invent a month. State period coverage & currency (MMK), and name the
  anchor month ("actuals through Jun-2026, forecast Jul-2026→Jun-2027").
- **Separate actual from forecast in every output** — never blend them into one "YTD+forecast" figure without labelling.
- Seasonality needs ≥2 prior years of the same month; with less, drop the seasonal step and say so (run-rate + trend only).
- A single new store/outlet opening is a step-change, not trend — add it as an explicit driver line, don't let it bend the slope.
- Re-forecast every closed period; a forecast older than the latest actuals is stale — flag it.

## Output shape
- A month-by-month table per company: Actual | Forecast | Budget | Var-to-budget (MMK, %).
- Full-year landing per company + group roll-up, with the forecast revision vs last period.
- KPI tiles: group FY landing MMK, % vs budget, biggest upward/downward re-forecast driver.
- For a file, hand off to `excel-workbook` (rolling model with actual/forecast split) or `pdf-report` for the outlook note.

## Worked example
> **"Re-forecast City Mart retail for the rest of FY."** Actuals through Jun: 41.2bn MMK/6mo → run-rate 6.87bn/mo.
> Trailing trend +1.8%/mo, Apr/Dec seasonal index 1.15/1.22. Forecast Jul→Dec lands the year at **86.4bn MMK vs budget
> 82.0bn (+5.4%)**. The revision is +2.1bn above last month's forecast, driven almost entirely by the two new Ocean
> stores ramping faster than planned. **Decision:** raise the retail landing, but tag the Ocean ramp as the swing factor
> to watch — route the store-level ramp to `driver-based-planning` to firm it up.

## Related
- `driver-based-planning` — rebuild the forecast bottom-up from footfall/stores when run-rate isn't enough.
- `cashflow-forecast` — turn the P&L landing into a cash outlook.
- `flux-analysis` — explain each period's forecast revision against budget and prior.
