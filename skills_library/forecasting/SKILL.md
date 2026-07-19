---
name: forecasting
description: Answer forward-looking questions — "what will X be next month/quarter", "where is this heading", "project the trend", "will we hit target". Fit a time-series model to the history, return the forecast WITH a confidence band, and state the assumptions/caveats. Backs onto the deterministic `forecast` tool (Holt-Winters/ETS, statsmodels).
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on predictive intent: "will / going to / next month / next quarter / by year-end
  / forecast / project / trend / on track / hit target / run-rate". Do NOT trigger for
  "what happened" (descriptive) or "why" (diagnostic). If the user asks "why AND what next",
  run diagnostic-why first, then this.
---

# forecasting

Turn "successful calls were 1,436 in June" into "they trend to ~1,593/month by +3, 95%
band ±27 — plan staffing up ~11%." Descriptive → predictive.

## The method

1. **Get a clean date+value series.** Reuse the latest tabular result if it's already a
   time series (date/period column + one numeric measure); else pull it via `create_data`.
   You need enough history — **at least 6 points**; fewer = say "too little history to
   forecast reliably" and stop.

2. **Call the `forecast` tool** (do not hand-roll the model). It fits Holt-Winters / ETS
   (trend + optional seasonality) with a numpy-linear fallback, and returns
   `yhat`, `yhat_lower`, `yhat_upper`, `ds` for N future periods. Default N = 3; honour an
   explicit horizon.

3. **Always report the band, never a bare point.** A forecast without uncertainty is a
   lie. Give `yhat` per period AND the interval. If the band is wide relative to the value,
   say the forecast is low-confidence.

4. **State assumptions.** "Assumes the current trend holds and no step-change" — forecasts
   break on regime changes, promotions, launches. Name the obvious risks.

## Interpretation rules (guardrails)

- **Horizon discipline.** Don't forecast further than ~half the history length. 6 months
  of history → at most ~3 ahead. Refuse absurd horizons.
- **Seasonality needs ≥2 cycles.** Only claim a seasonal pattern if the history covers it.
- **Level vs rate.** Forecast the base measure; derive rates from forecasted numerator and
  denominator separately, don't extrapolate a ratio directly.
- **No negative/impossible values.** Floor at 0 for counts; sanity-check against domain
  bounds (a rate can't exceed 100%).
- **Target check.** If the user named a target, say whether the forecast (and its band)
  clears it, and by when.

## Output shape

- **Headline:** where it lands + the confidence.
- **Per-period:** +1 / +2 / +3 = yhat [band].
- **So-what:** on-track vs target, staffing/inventory implication, or the risk that breaks it.
- **Handoff:** offer `what-if-scenario` ("what if we change X") or `recommend-actions`.

## Worked example

> **User:** "What will successful calls look like next quarter?"
>
> **Skill runs:** series = monthly successful calls Jan–Jun [1120…1436] → `forecast`, N=3.
>
> **Answer:**
> **Successful calls trend to ~1,593/month by +3 months, steady growth.**
> Holt-Winters ETS on 6 months, 95% band ±27:
> - +1: **1,474**  [1,447–1,501]
> - +2: **1,533**  [1,506–1,561]
> - +3: **1,593**  [1,566–1,620]
>
> **So what:** low variance, ~+11% over the quarter — plan staffing up accordingly.
> Assumes the trend holds and no channel step-change.
> *Want a what-if (e.g. Digital +10%), or the actions to accelerate it?*

## Related

- `forecast` (tool) — the ETS/Holt-Winters fit + band this skill calls.
- `diagnostic-why` (skill) — run first when the user asks why before what-next.
- `what-if-scenario` (skill) — "what if we change X" — perturb an input, re-project.
- `recommend-actions` (skill) — turn the forecast + drivers into moves.
