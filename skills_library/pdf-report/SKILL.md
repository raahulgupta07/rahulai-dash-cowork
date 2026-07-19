---
name: pdf-report
category: documents
when: on_intent
produces: files
---

# pdf-report

Render a designed, consulting-quality **PDF** report from a structured SPEC.
The model writes the analysis and decides the structure; `scripts/build.py`
renders the polished document — a cover page, executive summary, a KPI card
band, per-section prose + native charts + styled tables + accent callouts, and
a numbered recommendations block.

Use this when the user asks for a **report, brief, review, or write-up as a
PDF** (a "deck" is the sibling slide skill; a Word doc is `docx-report`, which
shares this exact SPEC shape). Prefer PDF when the deliverable is meant to be
read, printed, or emailed rather than edited.

## How to run

The script reads the SPEC as JSON from the `SPEC` environment variable and
writes `report.pdf` to the current working directory:

```bash
SPEC='{"title": "...", ...}' python3 scripts/build.py
# -> WROTE report.pdf
# -> QA: pages=3 sections=2 charts=1ok/0fail tables=1 placeholders=0
```

Only reportlab, matplotlib (Agg), PIL and the stdlib are required — no network,
no headless browser, no office suite, no TTF fonts (built-in Helvetica only).
The script is **fail-soft**: any malformed field degrades gracefully and it
always emits a valid `report.pdf` rather than raising.

## SPEC schema

All fields are optional except `title`. Extra keys are ignored.

```json
{
  "title": "2024 Revenue Performance Review",
  "subtitle": "Full-year results, growth drivers, and 2025 outlook",
  "kicker": "Finance & Strategy",
  "meta": {
    "prepared_by": "Analytics Office",
    "period": "FY2024 (Jan-Dec)",
    "dataset": "Consolidated GL + POS",
    "confidence": "High"
  },
  "exec_summary": "A real narrative paragraph — the 'so what', not a data dump.",
  "kpis": [
    {"label": "Total Revenue", "value": "430.9B", "delta": "14.2% YoY", "dir": "up"}
  ],
  "sections": [
    {
      "heading": "Monthly Revenue Trajectory",
      "body": "Analysis prose that interprets the chart/table below it.",
      "chart": {
        "type": "bar",
        "title": "Monthly revenue, 2024",
        "categories": ["Jan", "Feb", "..."],
        "series": [{"name": "Revenue", "values": [28000000000, 27000000000]}],
        "highlight_category": "Oct"
      },
      "table": {
        "columns": ["Location", "Revenue", "YoY Growth"],
        "rows": [["Metro Central", 41200000000, "9.1%"]]
      },
      "takeaway": "The one-sentence conclusion a reader should leave with."
    }
  ],
  "recommendations": [
    "Lead sentence is bolded. The remainder explains the why and the how."
  ]
}
```

### Field reference

| Field | Type | Notes |
|---|---|---|
| `title` | str | Cover title and running header. Required. |
| `subtitle` | str | Cover subtitle. |
| `kicker` | str | Small tracked uppercase eyebrow on the cover. Defaults to `meta.prepared_by` then "CityAgent Analytics". |
| `meta` | object | Up to 6 label/value pairs rendered as a spec sheet on the cover. Keys are uppercased; `_` becomes a space. |
| `exec_summary` | str | One-to-two paragraph narrative. Write the argument, not a metric list. |
| `kpis[]` | object[] | Up to 4 cards. `label`, `value`, `delta`, `dir` in `up`/`down`/`flat`. `up`=green ▲, `down`=red ▼, else muted. |
| `sections[]` | object[] | Each has `heading`, `body`, optional `chart`, `table`, `takeaway`. |
| `chart.type` | str | `bar`, `line`, or `pie`. |
| `chart.categories` | str[] | X-axis / slice labels. |
| `chart.series[]` | object[] | `name` + numeric `values`. Multiple series = grouped bars / multi-line. |
| `chart.highlight` / `highlight_category` | int / str | Single-series bar: emphasizes one bar in accent, mutes the rest. |
| `table.columns` / `table.rows` | str[] / any[][] | Numeric columns auto-right-align. Capped at 28 rows with a "+N more" note. |
| `takeaway` | str | Accent left-border callout after a section's visuals. |
| `recommendations[]` | str[] | Numbered; the first sentence of each is bolded. |

## Design guidance (write specs that render well)

- **Prose, not dumps.** `exec_summary`, `body`, and `takeaway` should read like
  a consultant wrote them. Put the numbers in the KPI band, charts, and tables;
  use the prose to say what they *mean*.
- **One visual per point.** Give each section at most one chart and one table.
  Pair every visual with a `body` that interprets it and a `takeaway` that
  concludes it.
- **Feed charts raw numbers.** Pass `49000000000`, not `"49B"` — the chart
  auto-formats magnitudes on axes and value labels (bars with ≤13 categories get
  labeled). Value strings would be plotted as zero.
- **Use highlight to make a point.** On a single-series bar chart, set
  `highlight_category` to the bar that carries the story; everything else recedes
  to slate so the eye lands where you want it.
- **KPIs earn their deltas.** Always set `dir` so the delta gets the right color
  and arrow. A KPI without a `delta` is fine; a wrong-colored one is not.
- **Keep tables scannable.** 3–6 columns, ≤28 meaningful rows. If you have more,
  aggregate or pick the top N in the spec rather than dumping and relying on the
  cap.
- **Recommendations are imperatives.** Start each with a verb and a crisp lead
  sentence ("Codify the October playbook."), then one sentence of rationale.

## Theming (optional)

An optional top-level `theme` object lets you choose a palette that fits the
subject. Every key is optional; **omit `theme` entirely to get the default
CityAgent look** (the Brand tokens below).

```jsonc
"theme": {
  "accent":   "#0F4C81",   // the ONE emphasis color — headings rule, KPI + chart accent
  "ink":      "#16181D",   // primary text (keep it dark)
  "muted":    "#5B636E",   // secondary text, axis labels
  "surface":  "#FFFFFF",   // page background (keep it light)
  "card":     "#F0F4F8",   // KPI card + table zebra + takeaway fill
  "hairline": "#E2E8F0",   // table rules, header/footer keylines
  "palette":  ["#0F4C81", "#5A6C7C", "..."]   // up to 6 chart colors; [0] = accent
}
```

- Values are hex — `#RRGGBB` or `#RGB`, and a missing `#` is tolerated. An
  invalid value is **ignored**: that token keeps its default and a `QA WARNING`
  line is printed. A fully garbage theme falls back to the default.
- **Contrast is auto-guarded and never fails:** ink is kept legible on the
  surface, the accent is darkened until it reads, and card/surface are forced
  apart. You cannot ship an unreadable report.
- Omit `palette` and four muted companions are derived from the accent. The
  chart **highlight is always the accent**; de-emphasized bars use the first
  companion, a neutral. A supplied `palette` is used as-is for multi-series.
- **Delta colors stay semantic** — up is green, down is red — and are not
  themeable (they are only contrast-checked against the surface).
- The QA line reports the theme, e.g. `theme=custom(accent #0F4C81)` or
  `theme=default`.

### Designing a palette
Fit the palette to the subject:
- **Finance / banking** → deep navy or slate, one restrained accent.
- **Retail / consumer** → warm (terracotta, amber, clay).
- **Sustainability / environment** → greens.
- **Executive / board** → charcoal ink + a single confident accent.

Rules: exactly **one** accent; **muted** chart companions (not a rainbow); dark
ink on a light surface, **never light-on-light**. If the user names a brand color
or asks for the house / CityAgent brand, use it. If you're unsure, omit `theme`
and take the default.

## Brand

The **default** theme (used when `theme` is omitted): accent `#C2541E`, ink
`#211B14`, muted `#6F675C`, hairline `#E0DAD2`, card `#FBFAF6`, positive
`#2E7D5B`, negative `#B4432B`. Chart palette (highlight first): `#C2541E`,
`#5B6B79`, `#C99A5B`, `#7C9A92`, `#9B6A62`. Letter page, 0.9in side margins.
These live at the top of `scripts/build.py` as the fallback theme; a SPEC
`theme` object overlays them per-document (see **Theming** above).


## Filename
The title you set in SPEC becomes the saved file name (slugified). Phrase the title from the user's chat request — topic + period, e.g. 'October Revenue Spike Analysis'. Never generic ('Report'/'Deck'). Optional SPEC "filename" overrides it.
