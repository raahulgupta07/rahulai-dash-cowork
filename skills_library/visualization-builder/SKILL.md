---
name: visualization-builder
description: Choose the RIGHT chart for a finding and spec it well — chart-type selection by data shape and message, plus design guidance (encoding, ordering, labels, color). Prevents the pie-chart-with-12-slices mistake. Pairs with dashboard-pro's design system for the visual polish.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger whenever an answer will show a chart, or on request: "what chart / how should I
  visualize this / best way to show this". Runs BEFORE rendering so the chart type fits the
  message, then hands the styling to the dashboard-pro design system.
---

# visualization-builder

The wrong chart hides the insight; the right one makes it obvious. This skill picks the
chart type from the data shape and the message — then defers styling to `dashboard-pro` so
the result is both correct and beautiful.

## The method — chart selection by intent

1. **Name the message.** Comparison? Trend over time? Part-to-whole? Distribution?
   Relationship? Ranking? The message picks the chart, not the other way round.
2. **Match shape → chart:**
   - **Trend over time** → line (area if cumulative/one series).
   - **Compare categories** → bar (horizontal if labels long / many categories).
   - **Ranking** → sorted horizontal bar (never a pie).
   - **Part-to-whole** → stacked bar or treemap; pie ONLY for ≤4 slices.
   - **Distribution** → histogram / box.
   - **Relationship** → scatter.
   - **Single number vs target** → KPI tile with delta.
3. **Encode honestly.** Sort by value (not alphabetical) for ranking; start bars at zero;
   one color unless category IS the variable; direct-label over legend when few series.
4. **Hand off styling** to `dashboard-pro`: tokens, muted palette, tabular-nums, area fills,
   emphasized endpoint — the design system does the polish.

## Interpretation rules (guardrails)

- **No pie beyond 4 slices; never for ranking.** The most common bad chart.
- **Bars start at zero; lines needn't.** Truncated bar axes lie.
- **Sort for meaning.** Ranking sorts by value; time stays chronological.
- **One message per chart.** If it needs two axes to tell two stories, make two charts.
- **Color is not the only signal.** Encode with position/length too (accessibility).

## Output shape

- **Chart:** the chosen type + why it fits the message.
- **Spec:** x/y, series, sort order, labels, single-vs-multi color.
- **Style:** "render via dashboard-pro tokens."

## Worked example

> **Finding:** success rate by 6 channels, ranking intent.
>
> **Use a sorted horizontal bar** (6 categories, long labels, ranking) — NOT a pie.
> Sort descending by rate, single accent color, direct-label the %, zero baseline.
> Style with dashboard-pro tokens (muted, tabular-nums, emphasized top bar).

## Related

- `dashboard-pro` (skill) — the design system this hands styling to.
- `insight-synthesis` (skill) — the message the chart must carry.
- `dashboard-specification` (skill) — many charts assembled into a dashboard.
