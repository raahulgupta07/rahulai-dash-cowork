---
name: dashboard-artifact
description: Build an interactive React dashboard artifact (create_artifact mode="page") that renders inside CityAgent's sandboxed iframe using the built-in artifact-globals runtime — KPICard, EChart, SectionCard, useFilters cross-filtering, exportCSV, and the shared "dash" ECharts theme. Use this lane when the user wants a rich, clickable, filterable dashboard (not the fixed-layout dashboard-pro spec). Data arrives pre-loaded in window.ARTIFACT_DATA — never fetch.
version: 1
scope: org
category: Documents
---

# dashboard-artifact

## Why this exists — and when NOT to use it

CityAgent has **two** dashboard lanes. Pick deliberately:

| Lane | Skill | Output | Use when |
|---|---|---|---|
| **Spec** | `dashboard-pro` | compact JSON spec → fixed native Vue renderer (`DashboardSpecGrid`) | executive read-out, identical layout every run, the build must never fail mid-code |
| **Artifact** (this) | `dashboard-artifact` | a React/JSX blob → sandboxed iframe + `artifact-globals.js` | the user wants **interactivity**: cross-filtering, drill, custom layout, bespoke widgets |

If the ask is "give me the numbers, cleanly" → use **dashboard-pro** (it can't fail mid-generation). Reach for
this artifact lane only when interactivity or a non-standard layout is the point. The trade-off is real: a long
React generation can drop mid-stream, so keep the code tight and lean on the runtime helpers instead of
hand-rolling components.

## How it renders (the contract you MUST honour)

`create_artifact` with `mode="page"` stores your code in `artifact.content.code`. It renders inside a **sandboxed
iframe** where these are already global — do **not** import React, ECharts, or Tailwind, and do **not** emit
`<script src>` / `import` / `require`:

- **React** + hooks as bare globals: `useState`, `useEffect`, `useRef`, `useMemo`, `useCallback` (no `React.` prefix needed).
- **Tailwind** utility classes work directly in `className`.
- **ECharts** is loaded; use it only through the `EChart` component (it calls `echarts.init(el, 'dash')` with the shared theme).
- The runtime auto-mounts your **root component** — define a top-level `function App() { … }` (or assign `window.App`) that returns JSX. No `ReactDOM.render` call.

### Data is pre-loaded — NEVER fetch

Every query the agent already ran is injected as `window.ARTIFACT_DATA`. Read it with the `useArtifactData()`
hook. There is **no network in the sandbox** — a `fetch`/XHR will fail. Shape:

```js
const data = useArtifactData();        // { queries: [ … ] }
// data.queries[i] = {
//   title, query_id,
//   columns: [{ field, headerName, dtype }, …],   // or string[] in older payloads
//   rows:    [ { <field>: value, … }, … ],          // capped ~100 rows per query
//   dataModel / data_model_type: chart hint
// }
```

Numbers you show come straight from `rows` — the dashboard can never "fail to load" a value because nothing
is fetched at render time. (Live re-query on open is a separate feature: the **Refresh** button in
`ArtifactFrame.vue`, gated by `HYBRID_LIVE_ARTIFACTS`, re-runs the stored `step.code` and re-posts fresh
`ARTIFACT_DATA` — your component just re-renders. Write it to be pure over `ARTIFACT_DATA`.)

## Runtime helpers (use these — do not re-implement)

Source of truth: `frontend/public/libs/artifact-globals.js`. Keep this list in sync with it.

**Components**
- `KPICard({ title, value, subtitle, color, viz, rows, calc, className })` — accent top-stripe (`color`), uppercase
  label, big value, optional subtitle. Pass `viz`+`rows` to get the built-in ⓘ info popover (shows data/query/calc).
- `SectionCard({ title, subtitle, children, viz, rows, className })` — rounded panel wrapper for a chart/table.
- `EChart({ option, height, rows, viz, className })` — the ONLY way to draw a chart. `option` is a standard
  ECharts option object; theme `'dash'` is applied automatically. If `window.__DASH_EXPLORE !== false`, clicking a
  series element cross-filters the whole page (it resolves the clicked label back to a column via `rows`/`viz`).
- `FilterSelect`, `FilterSearch`, `FilterDateRange`, `FilterBar` — themed filter controls wired to the shared store.
- `LoadingSpinner({ size })`, `CustomTooltip`, `InfoPopover`.

**Hooks / utils**
- `useArtifactData()` → `window.ARTIFACT_DATA`.
- `useFilters()` → `{ filters, filterRows(rows, fieldMap?), setFilter(field, value), reset() }`. `filterRows` always
  reads LIVE from the store (no stale closure). Cross-filtering from chart clicks and `Filter*` controls all flow
  through this one store — call `filterRows(rows)` on every dataset you render and the whole page stays in sync.
- `fmt(n, opts)` → human number. `opts`: `{ currency:'USD'|true, decimals, pct:true }`. Auto K/M/B; `null → —`.
- `exportCSV(rows, { columns, filename })` → client-side download, RFC-4180 + UTF-8 BOM (Excel-safe).

## The design system (match dashboard-pro exactly — ONE product look)

Same identity as `dashboard-pro` so the two lanes are indistinguishable to the user. One accent; semantic colours
stay separate from it; muted categorical palette ≤ 6 series; `tabular-nums` on every stacked digit; charts breathe.

```
accent   #C2541E   accent-ink #A8330F
good     #2E7D5B   warn #B4772E   crit #C24545
categorical (rotate 1→6): #C2541E  #2E7D5B  #2F6DB0  #B4772E  #6C5CE0  #8A8175
neutrals(light): surface #FFFFFF  subtle #FBFAF7  border #E9E0D3  text #211B14  muted #8A8175
```

Apply via Tailwind classes / inline hex. Pass `color="#C2541E"` to the primary KPI; rotate the categorical list
for chart series. KPI value text uses `tabular-nums`. In ECharts `option`, keep gridlines faint, add an area fill
under the primary line, and emphasize the last point.

## Chart selection (perceptual — same rules as dashboard-pro)

Trend over time → **line** (area fill). Compare categories (≤ ~12) → **bar**, sorted by value unless the x-axis is
inherently ordered. Part-to-whole/ranking → **bar** desc. Single headline vs prior → **KPICard** + delta. Raw
detail → **table** (render from `rows`, `tabular-nums`, offer `exportCSV`). Cap x ≤ 24 points and ≤ 4 series per
chart; never rely on colour alone — legend labels carry the series.

## Skeleton (copy, then fill)

```jsx
function App() {
  const data = useArtifactData();
  const { filterRows } = useFilters();
  const q = (data.queries || [])[0] || { rows: [], columns: [] };
  const rows = filterRows(q.rows);                 // cross-filter-aware

  const total = useMemo(
    () => rows.reduce((s, r) => s + (Number(r.revenue) || 0), 0),
    [rows]
  );

  const trend = useMemo(() => ({
    xAxis: { type: 'category', data: rows.map(r => r.month) },
    yAxis: { type: 'value' },
    series: [{
      type: 'line', data: rows.map(r => r.revenue),
      areaStyle: { opacity: 0.12 }, smooth: true,
      itemStyle: { color: '#C2541E' },
      emphasis: { focus: 'series' },
    }],
    grid: { left: 40, right: 16, top: 24, bottom: 32 },
  }), [rows]);

  return (
    <div className="p-6 space-y-6 bg-[#FBFAF7] min-h-full">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <KPICard title="Revenue" value={fmt(total, { currency: 'USD' })} color="#C2541E"
                 viz={q} rows={rows} />
        {/* …more KPIs… */}
      </div>
      <SectionCard title="Monthly Trend" viz={q} rows={rows}>
        <EChart option={trend} height={340} rows={rows} viz={q} />
      </SectionCard>
      <div className="flex justify-end">
        <button onClick={() => exportCSV(rows, { filename: 'revenue.csv' })}
                className="text-sm text-[#C2541E] hover:text-[#A8330F]">Export CSV</button>
      </div>
    </div>
  );
}
```

## Rules / landmines

- **Never** `import`, `require`, or `<script src>` — everything is a global. **Never** fetch — data is in `ARTIFACT_DATA`.
- Guard every access: `(data.queries || [])`, `Number(r.x) || 0`. A thrown render kills the whole iframe.
- Always draw charts through `EChart` (gets theme + click-to-filter + info popover); a raw `echarts.init` loses all three.
- Run every dataset through `filterRows(rows)` so chart clicks and `Filter*` controls actually cross-filter.
- Keep the blob tight — long generations can truncate. Reuse the helpers instead of hand-building cards/tooltips.
- Match the palette above; don't introduce a new accent (that's the fastest way to make it look off-brand).

## Related

- `dashboard-pro` — the fixed-spec lane; use it when the build must never fail mid-code and layout must be identical every run.
- `visualization-builder` — a single chart/viz rather than a whole dashboard.
- `data-visualization` (external, installable via universal import) — deeper perceptual / colourblind reference if you extend chart types.
