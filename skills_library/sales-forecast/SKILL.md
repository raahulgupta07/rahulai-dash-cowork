---
name: sales-forecast
when: on_intent
description: Forecast sales/CRM bookings for the period — weighted pipeline (Σ deal value × stage probability) blended with run-rate and a commit/best-case/worst-case range — so City Holdings' trade-sales and distribution leaders (Pahtama, Premium) get a defensible number, not a hopeful one.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "what's the sales forecast", "will we hit the number this quarter", "weighted
  pipeline / expected bookings", "commit vs best case", "forecast by rep / territory / product". Needs: open
  opportunities with value (MMK), stage & stage win-probability (or historical win rate), close date, plus
  recent actual bookings for run-rate, and the target. Produces: a weighted forecast, a run-rate cross-check,
  a commit/best/worst range, gap-to-target, and the deals that swing it.
---

# sales-forecast

A forecast is a promise the business plans against — cash, stock buys, production. City Holdings' leaders need a sales number they can defend, blending two independent reads: the bottom-up **weighted pipeline** (each open deal valued at its stage's real win probability) and the top-down **run-rate** (recent bookings pace extended). When the two agree, confidence is high; when they diverge, that gap is the story. This skill produces that number with an honest range and names the deals that make or break it.

## The method
1. **Weighted pipeline.** `forecast = Σ (deal value × stage win-probability)` over open deals closing in the period. Use the segment/stage win rates from `win-rate`, not flat guesses; add already-Won bookings.
2. **Run-rate cross-check.** Extend recent actuals: `run-rate = avg period bookings × periods remaining` (or MTD ÷ elapsed × total). A second, pipeline-independent read.
3. **Scenario range.** Commit = high-probability (late-stage) + won; Best = commit + realistic upside; Worst = won + only near-certain. State the assumption behind each.
4. **Gap to target.** Forecast − target = surplus/shortfall; identify the specific deals (the "swing" late-stage deals) that close the gap.
5. **Reconcile & call.** Where weighted and run-rate diverge, explain why (lumpy big deal, pull-forward, seasonality) and give a single called number with its band.

## Interpretation rules (guardrails)
- Real numbers only, MMK; state the **period**, the as-of date, and the probabilities/win-rates used.
- **Exclude stale and duplicate deals** and any past their close date — they inflate weighted pipeline; never fabricate a deal, a probability, or a "commit".
- Weighted pipeline is only as honest as the stage probabilities — anchor them to actual historical win rates by stage/segment, and say so.
- Show BOTH weighted and run-rate; a forecast from one read alone hides the risk. Lead with the reconciled number + range, not a false single point.
- One large deal can dominate a small pipeline — call out concentration (top-deal % of forecast) rather than burying it.
- Don't over-fit run-rate to a seasonal spike; note the season (e.g. pre-Thingyan trade stocking).

## Output shape
- **Headline:** called forecast (MMK) + range (worst / commit / best) + gap to target.
- **Table:** weighted-pipeline vs run-rate reconciliation; forecast by segment/rep/product; the swing deals.
- **Chart:** commit/best/worst bars vs target; forecast trend (hand to `visualization-builder`).
- **So-what:** the swing deals to close and the gap-closing action; pulls stage weights from `win-rate`, pipeline from `sales-pipeline`, quota gaps → `quota-attainment`; exec view → `pdf-report`, model → `excel-workbook`.

## Worked example
> **User:** "Forecast Q3 trade-sales and tell me if we make the MMK 800M target."
>
> Weighted pipeline **MMK 640M** (won 310 + weighted-open 330); run-rate **MMK 720M**. Reconciled call **≈ MMK 700M**, band 560 (worst) / 700 (commit) / 880 (best) → **~MMK 100M short** of target. Two late-stage deals (MMK 180M combined) are **26% of the forecast** — if both slip, worst case bites.
>
> **So what:** we're ~MMK 100M short and dangerously concentrated in two deals — put the top two Negotiation deals on a close plan this week and pull MMK 120M of Proposal-stage upside forward, or reset the target. Feed the shortfall to `quota-attainment`.

## Related
- `sales-pipeline` (skill) — supplies the open weighted pipeline this forecasts from.
- `win-rate` (skill) — supplies the stage/segment probabilities used to weight.
- `demand-forecast` (skill) — the volume/units forecast that should reconcile with this bookings view.
