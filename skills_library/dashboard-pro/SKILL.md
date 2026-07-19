---
name: dashboard-pro
description: Build an executive dashboard as a small deterministic SPEC (decision + insights + KPI cards + charts) that a fixed, world-class native renderer draws. One theme, identical layout every run, the build can never fail mid-code. Design grammar ported from Tremor / shadcn-charts / Geist and the data-visualization perceptual rules, expressed in CityAgent's warm identity.
version: 2
scope: org
category: Documents
---

# dashboard-pro

## Why this exists

The default "page" dashboard is a 20–26k-character React app the model writes in one
shot. That long generation drops mid-stream ("dashboard build stopped at 1000 chars") and
produces a different layout every run. This is the dashboard analogue of **deck-pro**: the
model emits a **compact JSON spec** and a deterministic native renderer
(`DashboardSpecGrid.vue`, rich mode) draws it — **same layout every time, one theme, no
giant generation to fail**. Gated by `HYBRID_DASHBOARD_PRO`.

The spec is assembled **deterministically on the backend** from the visualizations the agent
already produced (`build_rich_dashboard_spec`) plus the report's sense-making
(`read_report_decision`). No extra LLM call. This document is the contract that spec follows
AND the design system the renderer draws — keep the three in sync (this file · the backend
palette `_ACCENTS` in `dashboard_spec.py` · the `--ds-*` tokens in `DashboardSpecGrid.vue`).

## The design system (ONE theme — ported, world-class)

We deliberately ship **one** theme, not a theme picker: a single, consistent look reads as a
product, not a toy. The grammar is lifted from the best BI systems (Tremor, shadcn/ui charts,
Vercel Geist) and the perceptual rules from data-visualization practice, then dressed in
CityAgent's warm identity.

**Principles (non-negotiable):**
1. **One accent.** Spend boldness in one place — the CityAgent terracotta `#C2541E`. Everything
   else is quiet neutral.
2. **Semantic colours are SEPARATE from the accent.** Good / warning / critical never double as
   the brand colour, so "attention" always reads the same.
3. **Muted categorical, ≤ 6 series.** No saturated rainbow. Ordered for maximum separation and
   colourblind legibility.
4. **Numbers align.** `font-variant-numeric: tabular-nums` everywhere digits stack (KPI values,
   deltas, tables, axis ticks).
5. **Charts breathe.** Faint gridlines, an area fill under the primary line, an emphasized last
   point (the eye lands on the latest value), rounded bar tops.
6. **Never colour alone.** Encode state with a label/stripe/chip too (accessibility).
7. **Both themes.** Light + dark via `--ds-*` tokens; the `<canvas>` reads the same tokens via
   `getComputedStyle`, so charts track the theme exactly.

### Token palette (source of truth = `--ds-*` in `DashboardSpecGrid.vue`)

```
accent      #C2541E   accent-ink #A8330F   accent-soft #FBF3E6   (dark #2C2115)
good        #2E7D5B   good-soft  #E4F1EA
warn        #B4772E   warn-soft  #FBF0DE
crit        #C24545   crit-soft  #FBE4E4
--- neutrals (light) ---
surface #FFFFFF  subtle #FBFAF7  border #E9E0D3  hairline #F0E8DC
text #211B14  body #4A453E  muted #8A8175  grid rgba(0,0,0,.06)
--- neutrals (dark) ---
surface #231F1A  subtle #1C1915  border #3A342C  hairline #2E2820
text #F3EBDD  body #D6CDBF  muted #A89E90  grid rgba(255,255,255,.10)
```

### Categorical series palette (muted, colourblind-aware, on-brand)

```
1 #C2541E  terracotta (accent / primary series)
2 #2E7D5B  teal-green
3 #2F6DB0  muted blue
4 #B4772E  ochre
5 #6C5CE0  muted violet
6 #8A8175  warm slate
```

Rotation order maximises adjacent-hue separation; ≤ 6 kept so no two series are hard to tell
apart. This exact list is `_ACCENTS` in `dashboard_spec.py` — keep them identical.

### Decision banner encodes urgency

`decision.level` → banner colour: **ACT → critical** (red), **WATCH → warning** (amber),
**HOLD → good** (green). Renderer class `.lvl-act|.lvl-watch|.lvl-hold`.

## Chart selection (perceptual rules, ported from data-visualization)

Pick the chart from the *question*, not habit:

| Question / data shape | Chart |
|---|---|
| Trend over time (date + measure) | **line** (area fill) |
| Compare categories (dim + measure, ≤ ~12) | **bar** |
| Part-to-whole / ranking | **bar**, sorted desc |
| Single headline number vs prior | **kpi** card + delta |
| Raw detail / many columns | **table** |

Rules: sort bars by value (not alphabetically) unless the x-axis is inherently ordered
(time, ordinal). Cap x ≤ 24 points and ≤ 4 series per chart (readability > completeness — and
`log()` the truncation). Never rely on colour alone to distinguish series — the legend labels
carry it too.

## The spec contract (v1 — unchanged)

`artifact.content.spec`:

```json
{
  "kind": "dashboard",
  "title": "CRM Executive Dashboard — Jan–Jun 2025",
  "version": 1,
  "rich": true,
  "decision": {
    "level": "WATCH",              // WATCH | ACT | HOLD
    "confidence": "MEDIUM",        // LOW | MEDIUM | HIGH
    "headline": "Usage patterns show high variability across brands",
    "detail": "Investigate if high-usage outliers are specific segments or misuse."
  },
  "insights": [
    "Top brand \"Ensure\" accounts for 65.2% of total volume.",
    "Overall successful call rate: 64.3% (7.5K of 11.7K)."
  ],
  "widgets": [
    {
      "id": "w1", "order": 0, "type": "kpi", "title": "Total Completed Calls",
      "value": 11700, "unit": "", "sub": "Jan–Jun 2025", "delta": 8.3,
      "accent": "#C2541E",
      "explain": {
        "reading": "11.7K calls completed across all channels.",
        "why": "Aggregate CRM outreach volume.",
        "sowhat": "Baseline for capacity planning.",
        "do": "Compare against the H1 target."
      }
    },
    {
      "id": "w2", "order": 1, "type": "chart", "title": "Monthly Call Trend",
      "chart_type": "line",
      "x": ["Jan","Feb","Mar","Apr","May","Jun"],
      "series": [
        { "name": "Successful",   "color": "#2E7D5B", "data": [1050,1180,1240,1290,1330,1436] },
        { "name": "Unsuccessful", "color": "#C24545", "data": [720,700,690,710,680,674] }
      ]
    },
    {
      "id": "w3", "order": 2, "type": "table", "title": "Master Table",
      "columns": [{ "field": "month", "headerName": "Month" }],
      "query_id": "…"
    }
  ]
}
```

### Rules

- **Numbers are embedded** for `kpi` and `chart` widgets — the renderer never fetches for them,
  so a widget can never fail to load. Only `table` widgets keep a `query_id` and use the
  existing per-widget fetch.
- **Caps** (keep the spec < ~6 KB): `x` ≤ 24 points, ≤ 4 series per chart, plain JSON numbers.
- **Widget types**: `kpi` (single value + optional `explain` 4-tier reading/why/sowhat/do),
  `chart` (`line` or `bar`, embedded `x` + `series`), `table` (fallback, `query_id`).
- **colors** come from the categorical palette above (rotate 1→6). **accent** on a KPI = its
  stripe colour.
- **decision / insights** come from the report's sense-making; both optional — the dashboard
  renders fine without them.
- **Fail-soft**: a viz that can't be parsed into a widget is skipped, not fatal. Zero widgets
  parse → the build falls back to the React-blob path.

## Layout the renderer draws (fixed, every run)

1. Decision banner (if `decision`) — coloured by level
2. Key Insights card (if `insights`)
3. Widget grid, sorted by `order`, responsive 2-col → 1-col:
   - KPI card — accent stripe, uppercase label, big serif value (tabular), sub, delta chip
     (good/crit), `▾ Explain`
   - Chart card — native `<canvas>` line/bar: faint grid + value ticks, area fill, emphasized
     endpoint, rounded bars, x labels
   - Table card — existing per-widget fetch, tabular numbers

## Related

- `deck-pro` — same deterministic-builder pattern for slide decks; shares the warm palette.
- `data-visualization` (external, installable via universal import) — deeper perceptual /
  colourblind / accessibility reference if you extend chart types.
- `kpi-snapshot`, `business-metrics-calculator`, `time-series-trend`, `segmentation-analysis`
  — compute the numbers that fill the spec.
