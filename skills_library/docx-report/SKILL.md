---
name: docx-report
category: documents
when: on_intent
produces: files
---

# docx-report

Render a **consulting-grade Microsoft Word report** (`report.docx`) from a JSON
spec. You (the model) decide the structure and write the analysis prose; the
script does the design — cover page, executive summary, KPI card band, per-section
prose with native charts and cleanly styled tables, optional takeaway callouts,
and numbered recommendations. One brand, one typographic system, live page
numbers.

## How to run

Put the spec in the `SPEC` environment variable (JSON) and run `build.py` in the
output directory. It always writes `report.docx` to the current directory and
prints `WROTE report.docx`. It never raises — malformed input degrades to a valid
document.

```bash
SPEC='{"title":"...","sections":[...]}' python3 build.py
```

Only `python-docx`, `matplotlib` (Agg), `PIL`, and the stdlib are used. No
network, no LibreOffice/soffice, no Node. Charts use matplotlib's bundled DejaVu
fonts.

## SPEC schema

All keys optional except `title`. Unknown keys are ignored; wrong types are
tolerated.

```jsonc
{
  "title":    "Annual Revenue & Growth Review",   // required-ish; drives cover + footer
  "subtitle": "Fiscal Year 2024 performance…",     // one line under the title
  "meta": {                                        // cover label/value list (uppercase labels)
    "prepared_by": "CityAgent Analytics",
    "period":      "Jan–Dec 2024",
    "dataset":     "sales_fact · locations_dim",   // long values: split on · • | for tidy wrap
    "confidence":  "High (audited GL)"
  },
  "exec_summary": "A real narrative paragraph — the story, not a data dump.",
  "kpis": [                                        // 1–5 cards in a single band
    {"label": "Total Revenue", "value": "430.9B", "delta": "14.2% YoY", "dir": "up"}
    // dir: "up" (green ▲) | "down" (red ▼) | "flat"/omitted (muted, no arrow)
  ],
  "sections": [
    {
      "heading":  "Monthly Revenue Trajectory",
      "body":     "Analysis prose — interpret the data, don't restate the table.",
      "chart": {                                   // optional
        "type":       "bar",                       // bar | line | pie
        "title":      "Monthly Revenue (billions)",
        "categories": ["Jan","Feb", "…"],
        "series":     [{"name": "Revenue", "values": [28.1, 29.4, "…"]}],
        "highlight_category": "Oct"                 // or "highlight": <index> — accents one bar
      },
      "table": {                                   // optional
        "columns": ["Location","Revenue","Share"],
        "rows":    [["Central Plaza","62,400,000","14.5%"], "…"]
      },
      "takeaway": "One-sentence so-what, rendered as an accent callout."
    }
  ],
  "recommendations": [                             // numbered; first sentence bolded
    "Lock eastern-region supply contracts before Q2. The record depends on…"
  ]
}
```

### Field behavior worth knowing
- **Cover**: accent band, uppercase kicker "CITYAGENT INSIGHTS", 30pt ink title
  (not accent), muted subtitle, `meta` as an uppercase-label / value list. Long
  `meta` values wrap tidily when separated by `·`, `•`, or `|`.
- **Table of contents**: auto-added only when there are **≥ 3** sections with headings.
- **KPI band**: up to 5 cards. `value` is the hero number; `delta` is colored by `dir`.
- **Charts**: y-axis is magnitude-aware (`49000000000` → `49B`). Single-series bar
  charts get value labels when ≤ 13 categories; `highlight`/`highlight_category`
  accents one bar and mutes the rest. Line charts get markers + a soft area fill.
- **Tables**: capped at 25 rows (with a "+N more" note). Columns whose cells are
  > 60% numeric auto right-align; the first column stays left. Header is ink-filled
  white; body rows zebra-stripe with hairline rules.
- **QA**: after building, the script scans for placeholder text
  (TODO / lorem / xxx / `[insert` / TBD) and verifies every chart spec produced an
  image, printing a `QA: …` line. It is advisory and never fails the build.

## Theming (optional)

An optional top-level `theme` object lets you choose a palette that fits the
subject. Every key is optional; **omit `theme` entirely to get the default
CityAgent look** (terracotta accent, warm neutrals).

```jsonc
"theme": {
  "accent":   "#0F4C81",   // the ONE emphasis color — headings rule, KPI + chart accent
  "ink":      "#16181D",   // primary text (keep it dark)
  "muted":    "#5B636E",   // secondary text, axis labels
  "surface":  "#FFFFFF",   // page background (keep it light)
  "card":     "#F0F4F8",   // KPI card + table zebra + takeaway fill
  "hairline": "#E2E8F0",   // table rules, footer keyline
  "palette":  ["#0F4C81", "#5A6C7C", "..."]   // up to 6 chart colors; [0] = accent
}
```

- Values are hex — `#RRGGBB` or `#RGB`, and a missing `#` is tolerated. An
  invalid value is **ignored**: that token keeps its default and the reason is
  added to the `QA:` line. A fully garbage theme falls back to the default.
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

## Writing & design guidance (for the model filling the SPEC)

- **Write prose, not dumps.** `exec_summary` and `body` should interpret — what
  changed, why it matters, what's at risk — not re-list numbers already in the
  table or chart. Lead with the conclusion.
- **One chart per point.** Pick the chart that carries the section's argument;
  use `highlight_category` to point the reader at the single bar that matters.
- **KPIs are headlines, not a metrics dump.** 3–5 numbers a reader would repeat
  from memory. Put the trend in `delta` and set `dir` honestly.
- **Takeaways are the "so what."** One sentence. Use for the conclusion the
  section's data forces, not a summary of it.
- **Recommendations: action first.** Start each with an imperative sentence
  (it gets bolded), then the justification. Make them specific and owned.
- **Keep meta honest.** `confidence`, `dataset`, and `period` set reader trust —
  fill them when you know them, omit when you don't.
- **Don't invent numbers.** If a value is unknown, leave the field out rather than
  writing a placeholder — the QA pass flags placeholders anyway.


## Filename
The title you set in SPEC becomes the saved file name (slugified). Phrase the title from the user's chat request — topic + period, e.g. 'October Revenue Spike Analysis'. Never generic ('Report'/'Deck'). Optional SPEC "filename" overrides it.
