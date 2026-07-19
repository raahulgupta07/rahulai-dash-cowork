#!/usr/bin/env python3
"""excel-workbook — the model designs the whole workbook (file lane).

The MODEL decides the sheets, KPIs, native charts, tables, number formats and
formulas that fit the question (a finance model, a sales summary, a forecast…).
This script renders that design into a real .xlsx with NATIVE Excel charts
(editable in Excel), formatted cells, and formula total rows.

Reads SPEC (JSON) from the SPEC env var. Writes workbook.xlsx to cwd.

SPEC shape:
  {
    "filename": "workbook.xlsx",
    "sheets": [
      { "name": "Dashboard", "type": "dashboard",
        "kpis":   [{"label": str, "value": number|str, "format": "currency|percent|number"}],
        "charts": [{"type": "bar|line|pie", "title": str,
                    "categories": [str], "series": [{"name": str, "values": [number]}]}] },
      { "name": "P&L Model", "type": "table",
        "table": {"columns": [str], "rows": [[cell]],
                  "number_formats": ["general|currency|percent|number", ...],  # per column
                  "total_row": true, "total_label": "Total"} }
    ]
  }
"""
import json
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

ACCENT = "C2541E"
CARD = "FBFAF6"
LINE = "E4DCCF"
INK = "211B14"
GREEN = "2E7D5B"

FMT = {
    "currency": '"$"#,##0',
    "currency2": '"$"#,##0.00',
    "percent": "0.0%",
    "number": "#,##0",
    "general": "General",
}
thin = Side(style="thin", color=LINE)
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def load_spec():
    raw = os.environ.get("SPEC") or os.environ.get("DECK_SPEC") or ""
    if not raw.strip():
        return {"sheets": []}
    try:
        return json.loads(raw)
    except Exception:
        return {"sheets": [{"name": "Note", "type": "table",
                            "table": {"columns": ["note"], "rows": [[raw[:2000]]]}}]}


def _num_fmt(key):
    return FMT.get((key or "general").lower(), "General")


def style_header_cell(c):
    c.font = Font(bold=True, color="FFFFFF", size=10)
    c.fill = PatternFill("solid", fgColor=ACCENT)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border = BORDER


def render_table(ws, table, start_row=1):
    cols = table.get("columns") or []
    rows = table.get("rows") or []
    if not cols:
        return start_row
    nfmts = table.get("number_formats") or []
    r0 = start_row
    for j, col in enumerate(cols, start=1):
        c = ws.cell(row=r0, column=j, value=str(col))
        style_header_cell(c)
    for i, row in enumerate(rows, start=1):
        rr = r0 + i
        for j in range(len(cols)):
            val = row[j] if j < len(row) else None
            c = ws.cell(row=rr, column=j + 1, value=val)
            c.border = BORDER
            fk = nfmts[j] if j < len(nfmts) else None
            if fk:
                c.number_format = _num_fmt(fk)
            if (i % 2) == 0:
                c.fill = PatternFill("solid", fgColor="F6F1EA")
            if isinstance(val, (int, float)):
                c.alignment = Alignment(horizontal="right")
    last_data_row = r0 + len(rows)
    # formula total row across numeric columns
    if table.get("total_row"):
        tr = last_data_row + 1
        ws.cell(row=tr, column=1, value=table.get("total_label", "Total")).font = Font(bold=True, color=ACCENT)
        for j in range(1, len(cols)):  # skip first (label) column
            colL = get_column_letter(j + 1)
            # sum only if the column looks numeric
            numeric = any(isinstance((rows[i][j] if j < len(rows[i]) else None), (int, float)) for i in range(len(rows)))
            if numeric:
                c = ws.cell(row=tr, column=j + 1, value=f"=SUM({colL}{r0+1}:{colL}{last_data_row})")
                c.font = Font(bold=True, color=ACCENT)
                fk = nfmts[j] if j < len(nfmts) else "number"
                c.number_format = _num_fmt(fk)
                c.alignment = Alignment(horizontal="right")
        last_data_row = tr
    # auto width
    for j, col in enumerate(cols, start=1):
        width = max(10, min(34, len(str(col)) + 2,
                            max([len(str(col))] + [len(str(r[j-1])) if j-1 < len(r) else 0 for r in rows]) + 2))
        ws.column_dimensions[get_column_letter(j)].width = max(12, width)
    return last_data_row


def add_native_chart(ws, chart, anchor_cell, data_top_row):
    """Write chart data to a staging block then add a native Excel chart."""
    ctype = (chart.get("type") or "bar").lower()
    cats = chart.get("categories") or []
    series = chart.get("series") or []
    if not cats or not series:
        return data_top_row
    # staging block starts far-right so it doesn't collide with KPIs (col H+)
    base_col = 8  # H
    hdr_row = data_top_row
    ws.cell(row=hdr_row, column=base_col, value="Category")
    for si, s in enumerate(series):
        ws.cell(row=hdr_row, column=base_col + 1 + si, value=s.get("name") or f"Series {si+1}")
    for ri, cat in enumerate(cats, start=1):
        ws.cell(row=hdr_row + ri, column=base_col, value=str(cat))
        for si, s in enumerate(series):
            vals = s.get("values") or []
            ws.cell(row=hdr_row + ri, column=base_col + 1 + si,
                    value=(vals[ri - 1] if ri - 1 < len(vals) else None))
    n = len(cats)
    if ctype == "pie":
        ch = PieChart()
        data = Reference(ws, min_col=base_col + 1, min_row=hdr_row, max_row=hdr_row + n)
        cats_ref = Reference(ws, min_col=base_col, min_row=hdr_row + 1, max_row=hdr_row + n)
        ch.add_data(data, titles_from_data=True)
        ch.set_categories(cats_ref)
    else:
        ch = LineChart() if ctype == "line" else BarChart()
        if ctype != "line":
            ch.type = "col"
        data = Reference(ws, min_col=base_col + 1, max_col=base_col + len(series),
                         min_row=hdr_row, max_row=hdr_row + n)
        cats_ref = Reference(ws, min_col=base_col, min_row=hdr_row + 1, max_row=hdr_row + n)
        ch.add_data(data, titles_from_data=True)
        ch.set_categories(cats_ref)
        ch.y_axis.majorGridlines = None
    ch.title = chart.get("title") or None
    ch.height = 7.2
    ch.width = 13
    ws.add_chart(ch, anchor_cell)
    return hdr_row + n + 2  # next free staging row


def render_dashboard(ws, sheet):
    ws.sheet_view.showGridLines = False
    ws["A1"] = sheet.get("name", "Dashboard")
    ws["A1"].font = Font(bold=True, size=16, color=ACCENT)
    # KPI cards row 3 (label) / row 4 (value)
    kpis = [k for k in (sheet.get("kpis") or []) if isinstance(k, dict)][:6]
    for i, k in enumerate(kpis):
        col = 1 + i
        cl = ws.cell(row=3, column=col, value=str(k.get("label", "")).upper())
        cl.font = Font(size=8, bold=True, color="6F675C")
        cl.fill = PatternFill("solid", fgColor=CARD); cl.border = BORDER
        cl.alignment = Alignment(horizontal="left")
        cv = ws.cell(row=4, column=col, value=k.get("value"))
        cv.font = Font(size=15, bold=True, color=INK)
        cv.fill = PatternFill("solid", fgColor=CARD); cv.border = BORDER
        if k.get("format"):
            cv.number_format = _num_fmt(k["format"])
        ws.column_dimensions[get_column_letter(col)].width = 16
    # charts stacked; anchor visible chart in col A, staging data in col H
    anchors = ["A6", "A22", "A38"]
    staging = 3
    for idx, chart in enumerate([c for c in (sheet.get("charts") or []) if isinstance(c, dict)][:3]):
        anchor = anchors[idx] if idx < len(anchors) else f"A{6 + idx*16}"
        staging = add_native_chart(ws, chart, anchor, staging)


def main():
    spec = load_spec()
    wb = Workbook()
    wb.remove(wb.active)
    sheets = spec.get("sheets") or []
    if not sheets:
        sheets = [{"name": "Sheet1", "type": "table", "table": {"columns": ["note"], "rows": [["(empty spec)"]]}}]
    for sh in sheets:
        if not isinstance(sh, dict):
            continue
        name = (sh.get("name") or "Sheet")[:31] or "Sheet"
        ws = wb.create_sheet(title=name)
        stype = (sh.get("type") or ("dashboard" if sh.get("kpis") or sh.get("charts") else "table")).lower()
        if stype == "dashboard":
            render_dashboard(ws, sh)
        else:
            start = 1
            if sh.get("title"):
                ws["A1"] = sh["title"]; ws["A1"].font = Font(bold=True, size=13, color=ACCENT)
                start = 3
            render_table(ws, sh.get("table") or {}, start_row=start)
    out = spec.get("filename") or "workbook.xlsx"
    if not out.lower().endswith(".xlsx"):
        out += ".xlsx"
    wb.save(out)
    print("WROTE", out)


if __name__ == "__main__":
    main()
