---
name: excel-workbook
when: on_intent
description: Build a real Excel workbook (.xlsx) that YOU design — you decide the sheets, KPI cards, native (editable) Excel charts, tables, number formats, and formulas that fit the question. A finance ask becomes a P&L model with budget-vs-actual and a forecast; a sales ask becomes a dashboard with charts. Not a raw data dump. Use whenever the user asks for Excel, a spreadsheet, a financial model, budget, forecast, or planning workbook.
version: 1
scope: org
category: Documents
produces: files
when_to_use: >
  ON INTENT for Excel / .xlsx / a spreadsheet / financial model / budget / forecast.
  YOU design the workbook. FIRST run your data queries (create_data), THEN decide the
  sheets and call run_skill_file with skill="excel-workbook", path="scripts/build.py",
  produces="files", params=<the SPEC below>.
---

# excel-workbook

The model designs the whole workbook. You pick the sheets, KPIs, chart types,
formulas and number formats that fit the user's intent; the script renders them as
a real .xlsx with **native Excel charts** (editable in Excel, not images),
formatted cells, and `=SUM` total rows.

## How to use it (design the workbook to fit the ask)

1. Run the queries you need (`create_data`) so the numbers are real.
2. Decide the sheets:
   - a **dashboard** sheet (`type: "dashboard"`) with KPI cards + native charts,
   - one or more **table** sheets (`type: "table"`) — e.g. a P&L model with
     budget/actual/variance, a monthly forecast, an assumptions sheet, raw data.
   Choose what fits: finance planning → P&L + Forecast + Assumptions; sales summary
   → Dashboard + Regional. Don't force a fixed template.
3. `run_skill_file(skill="excel-workbook", path="scripts/build.py", produces="files", params=<SPEC>)`.
4. Return the download link.

## SPEC

```json
{
  "filename": "CRM_Financial_Model.xlsx",
  "sheets": [
    {"name": "Dashboard", "type": "dashboard",
     "kpis":   [{"label": "Pipeline", "value": 18200000, "format": "currency"},
                {"label": "Win rate", "value": 0.34, "format": "percent"}],
     "charts": [{"type": "bar", "title": "Pipeline by region",
                 "categories": ["East","West","Central","South","North"],
                 "series": [{"name": "Pipeline", "values": [4100000,3810000,3600000,3500000,3200000]}]},
                {"type": "line", "title": "Monthly won",
                 "categories": ["Jan","Feb","Mar","Apr","May","Jun"],
                 "series": [{"name": "Won", "values": [1100000,1200000,1300000,1450000,1520000,1600000]}]}]},
    {"name": "P&L Model", "type": "table",
     "table": {"columns": ["Region","Budget","Actual","Variance","Var %"],
               "number_formats": ["general","currency","currency","currency","percent"],
               "rows": [["East",3900000,4100000,200000,0.051], ["North",3600000,3200000,-400000,-0.111]],
               "total_row": true, "total_label": "Total"}}
  ]
}
```

- `type: "dashboard"` → KPI cards (row 3/4) + native charts (`bar` col chart / `line` / `pie`).
- `type: "table"` → styled header + rows; `number_formats` per column
  (`currency|percent|number|general`); `total_row: true` adds a `=SUM(...)` formula row.
- Values must be **raw numbers** (18200000, 0.34) so formats and formulas work — never
  pre-formatted strings like "$18.2M" in cells (use those only in report prose).

## Guardrails

- **Real numbers only** from your query steps.
- **Design to the ask** — a finance question gets a model (budget/actual/forecast), not a data paste.
- Prefer native charts + formulas over static values where it adds analytical value.
- SPEC < 60 KB (large raw data → summarize or a single Data sheet).

## Output

- One `.xlsx` with the sheets you designed, downloadable via `/api/files/{id}/content`.

## Related

- `docx-report` / `pdf-report` — narrative report with charts.
- `deck-pro` — presentation (.pptx).
