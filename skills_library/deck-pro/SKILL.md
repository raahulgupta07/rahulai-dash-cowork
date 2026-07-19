---
name: deck-pro
title: Deck Pro — professional slide builder
description: Build a polished, presentation-ready PowerPoint (.pptx) with a title slide, exact-number KPI tiles, native charts (bar/line/pie) from data, and a takeaways slide. Deterministic layout engine — auto-fit text (no overlap), safe grid (nothing off-edge), brand theme. Use this instead of free-writing python-pptx.
metadata:
  produces: files
  config:
    SKILL_TITLE: "Deck Pro"
category: Documents
---

# Deck Pro

A **tested layout engine** for professional decks. It is NOT the model writing
python-pptx by hand — it is a fixed script that guarantees:

- **No text collision** — every text frame auto-fits its box (font shrinks), so a
  wrapped title can never overlap the subtitle.
- **Safe grid** — all shapes sit on a 12-column grid with real margins + footer
  clearance; nothing bleeds off-edge.
- **Native charts** — data becomes real pptx bar / line / pie charts (editable in
  PowerPoint), never text bullets pretending to be data.
- **Exact KPIs** — number tiles with optional up/down deltas, no emoji.
- **Brand theme** — 2 colors + 1 font, consistent across every slide.

## How to run it

Run `scripts/build_deck.py` with `run_skill_file` in **files** mode
(`produces="files"`). Pass the deck content as `params` — the tool injects it as
the `DECK_SPEC` the script reads. First get the real numbers with `create_data`,
then hand them to this skill.

```
run_skill_file(
  skill="deck-pro",
  path="scripts/build_deck.py",
  produces="files",
  title="Q2 CRM Summary",
  params={
    "title": "MM Conso — Q2 CRM Summary",
    "subtitle": "Jan–Jun 2025",
    "footer": "City Agent · Confidential · 2025",
    "theme": {"primary": "003087", "accent": "0072CE"},
    "kpis": [
      {"label":"Leads","value":"1,544","delta":"+6%"},
      {"label":"Successful","value":"7,526"},
      {"label":"Unsuccessful","value":"4,179"}
    ],
    "charts": [
      {"type":"bar","title":"Calls by Outcome",
       "categories":["Successful","Unsuccessful","Lead"],
       "series":{"Count":[7526,4179,1544]}},
      {"type":"line","title":"Monthly Volume",
       "categories":["Jan","Feb","Mar","Apr","May","Jun"],
       "series":{"Calls":[3100,3300,3600,3900,3700,4100]}}
    ],
    "bullets": {"title":"Key Takeaways","items":[
      "Successful calls dominate the funnel at 7,526.",
      "1,544 leads generated over the half-year."
    ]}
  }
)
```

## Build a REAL multi-slide deck — pass `slides[]`

For an actual presentation (10 slides, not 4), emit a top-level **`slides`** array
with ONE entry per slide you want, in order. Each entry has a `type` and its own
fields. This is the recommended shape for anything longer than a one-pager:

```
params = {
  "title": "MM Conso — Q2 CRM Summary",
  "footer": "City Agent · Confidential · 2025",
  "theme": {"primary": "003087", "accent": "0072CE"},
  "slides": [
    {"type": "cover", "title": "Q2 CRM Summary", "subtitle": "Jan–Jun 2025"},
    {"type": "section", "title": "1 · Overview", "subtitle": "What we measured"},
    {"type": "bullets", "heading": "Agenda",
     "items": ["Volume trend", "Outcomes", "Recommendations"]},
    {"type": "kpis", "heading": "Headline Metrics",
     "kpis": [{"label":"Leads","value":"1,544","delta":"+6%"},
              {"label":"Successful","value":"7,526"}]},
    {"type": "chart", "heading": "Monthly Volume",
     "chart": {"type":"line","categories":["Jan","Feb","Mar","Apr","May","Jun"],
               "series":{"Calls":[3100,3300,3600,3900,3700,4100]}}},
    {"type": "table", "heading": "Outcome Breakdown",
     "columns": ["Outcome","Count","Share"],
     "rows": [["Successful","7,526","64%"], ["Unsuccessful","4,179","36%"]]},
    {"type": "bullets", "heading": "Key Takeaways",
     "items": ["Successful calls dominate the funnel.", "Feb volume dipped 54%."]},
    {"type": "section", "title": "Thank you"}
  ]
}
```

### Slide types (per `slides[]` entry)

| `type` | fields | renders |
|--------|--------|---------|
| `cover` | `title`, `subtitle?`, `footer?` | branded title slide |
| `section` | `title`, `subtitle?` | big-title divider slide |
| `bullets` / `content` | `heading`, `items[]` (≤6) | sidebar takeaways slide |
| `kpis` | `heading?`, `kpis[]` `{label,value,delta?}` (≤4) | exact-number tiles |
| `chart` | `heading?`, `chart` `{type,categories[],series:{name:[nums]}}` | native chart |
| `table` | `heading?`, `columns[]`, `rows[][]` | native table |

Unknown/missing `type` falls back to a bullets slide (inferred from the entry's
keys). Each entry may carry its own `footer` (else the deck-level `footer`).

## Spec reference — simple fallback (no `slides`)

If you DON'T pass `slides`, the script emits the fixed 4-section deck below (title
+ KPIs + charts + takeaways). Use this only for a quick one-pager:

| key | meaning |
|-----|---------|
| `title` / `subtitle` / `footer` | title-slide text (auto-fit) |
| `kpis[]` | `{label, value, delta?}` — up to 4 exact-number tiles |
| `charts[]` | `{type: bar\|line\|pie, title, categories[], series:{name:[nums]}}` — up to 2 |
| `bullets` | `{title, items[]}` — sidebar takeaways slide (up to 6) |
| `theme` | `{primary, accent, bg, font}` — hex without `#` (optional) |

Every section is optional; omit what you don't need. In fallback mode the script
always emits a title slide, then KPIs / charts / takeaways when present. `theme`
applies in both modes.

## Theme — always brand the cover

Always pass a `theme` object in `params` with brand colors so the title slide
renders as a branded cover (not a plain white slide):

- `primary` — a DEEP brand color, used as the cover (title-slide) background.
- `accent` — a brighter brand color for highlights (KPI deltas, chart accents).

Both are hex WITHOUT the `#`. Choose them from the organization's brand palette or
the data context (e.g. a finance deck → navy `003087` + blue `0072CE`; a retail
deck → the retailer's colors). Example: `"theme": {"primary": "003087", "accent": "0072CE"}`.
If you truly have no brand signal, the org's saved deck theme is injected
automatically — but prefer passing an explicit, context-appropriate pair.

## After it runs — how to answer

When `run_skill_file` returns the file, the platform AUTOMATICALLY renders a
downloadable file card in the chat. So:

- DO NOT write a markdown download link like "👉 Download deck.pptx" or "[click
  here](…)" — there is nothing to link to and it will confuse the user.
- Just briefly confirm the deck is ready and summarize what's inside (e.g. "Your
  Q2 CRM deck is ready — cover, 3 KPI tiles, a calls-by-outcome bar chart, a
  monthly-volume line chart, and a takeaways slide.").
- The user downloads it from the file card. The file is auto-named from the deck
  `title`, so you don't need to mention or invent a filename.

## Rules

- Put the REAL figures from `create_data` into `kpis` and `charts` — never invent
  ranges. If you only have one number, show one KPI, not a fake spread.
- Chart `series` values must be plain numbers; `categories` are the x-axis labels.
- Keep it to ≤4 KPIs and ≤2 charts per deck for a clean executive look.
