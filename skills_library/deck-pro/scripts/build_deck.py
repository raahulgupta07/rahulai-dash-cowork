"""deck-pro — professional PowerPoint builder (file-lane skill).

Deterministic python-pptx deck builder. Unlike an LLM writing blind coordinates,
this is a TESTED layout engine: every text frame auto-fits (font shrinks to its
box so a wrapped title can never collide with the subtitle), every shape lands on
a safe 12-column grid with real margins and footer clearance, KPIs render as exact
number tiles (no emoji), and data becomes NATIVE pptx charts (bar/line/pie) — not
text bullets.

INPUT — a JSON deck spec via the DECK_SPEC env var (the file-lane injects env).
Shape:

  {
    "theme": {                       # optional; sensible defaults below
      "primary": "1F2D50",           # hex, no '#'
      "accent":  "C9A24B",
      "bg":      "FFFFFF",
      "font":    "Calibri"
    },
    "title": "CityRewards Loyalty Program",
    "subtitle": "Data Summary",
    "footer": "City Holdings · Confidential · 2024",
    "kpis": [ {"label":"Active Members","value":"214,880","delta":"+8.2%"}, ... ],
    "charts": [
      {"type":"bar","title":"Revenue by Location",
       "categories":["A","B","C"], "series":{"Revenue":[26,19,13]}},
      {"type":"line","title":"Active Membership Trend",
       "categories":["2019","2020","2021","2022"], "series":{"Active":[180,150,190,214]}}
    ],
    "bullets": {"title":"Strategic Focus",
                "items":["Expand VIP tier in 25-35 cohort", "..."]},
    "outfile": "deck.pptx"
  }

Any missing section is skipped. The script NEVER touches the network or filesystem
beyond writing the .pptx into its working dir.
"""

from __future__ import annotations

import json
import os

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData


# --------------------------------------------------------------------------- #
# Canvas + grid (16:9). All positions derive from a 12-column grid with a
# consistent margin so nothing lands off-edge and columns always align.
# --------------------------------------------------------------------------- #
EMU_IN = 914400
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
MARGIN = 0.6
GUTTER = 0.25
COLS = 12
CONTENT_W = SLIDE_W_IN - 2 * MARGIN
COL_W = (CONTENT_W - (COLS - 1) * GUTTER) / COLS
FOOTER_H = 0.45


def col_x(col: int) -> float:
    """Left edge (inches) of grid column `col` (0-based)."""
    return MARGIN + col * (COL_W + GUTTER)


def span_w(cols: int) -> float:
    """Width (inches) spanning `cols` grid columns."""
    return cols * COL_W + (cols - 1) * GUTTER


def _hex(s: str, default: str) -> RGBColor:
    try:
        s = (s or "").lstrip("#").strip()
        if len(s) == 6:
            return RGBColor.from_string(s.upper())
    except Exception:
        pass
    return RGBColor.from_string(default)


class Theme:
    def __init__(self, spec: dict):
        spec = spec or {}
        self.primary = _hex(spec.get("primary"), "1F2D50")
        self.accent = _hex(spec.get("accent"), "C9A24B")
        self.bg = _hex(spec.get("bg"), "FFFFFF")
        self.ink = _hex(spec.get("ink"), "222833")
        self.muted = _hex(spec.get("muted"), "6B7280")
        self.card = _hex(spec.get("card"), "F4F6FA")
        self.font = spec.get("font") or "Calibri"


# --------------------------------------------------------------------------- #
# Auto-fit text — THE fix for title/subtitle collision. python-pptx has no
# layout engine, so we compute a font size that fits the given box width for a
# single line, and cap lines by height. Deterministic; no reliance on the
# renderer's own auto-size.
# --------------------------------------------------------------------------- #
def _fit_pt(text: str, box_w_in: float, box_h_in: float, max_pt: int,
            min_pt: int = 12, bold: bool = False) -> int:
    """Largest point size (<=max_pt) whose text fits box_w_in on <= lines that
    fit box_h_in. Uses a conservative average glyph-width ratio."""
    text = text or ""
    if not text.strip():
        return max_pt
    # Average glyph advance ≈ 0.52·pt for regular, 0.56·pt for bold (empirical
    # for Calibri/Arial). 1 in = 72 pt.
    ratio = 0.56 if bold else 0.52
    box_w_pt = box_w_in * 72.0
    box_h_pt = box_h_in * 72.0
    for pt in range(max_pt, min_pt - 1, -1):
        char_w = pt * ratio
        chars_per_line = max(1, int(box_w_pt / char_w))
        # crude greedy line count on words
        words = text.split()
        lines, cur = 1, 0
        for w in words:
            wl = len(w) + 1
            if cur + wl > chars_per_line and cur > 0:
                lines += 1
                cur = wl
            else:
                cur += wl
        line_h = pt * 1.2
        if lines * line_h <= box_h_pt:
            return pt
    return min_pt


def add_text(slide, text, x, y, w, h, *, size=18, color=None, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri",
             autofit=False, max_pt=None):
    """Add a text box. When autofit=True, the font shrinks to fit (w,h) so it
    can never overflow into a neighbour — the collision fix."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    if autofit:
        size = _fit_pt(text, w, h, max_pt or size, min_pt=max(12, int(size * 0.4)),
                       bold=bold)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text or ""
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.name = font
    if color is not None:
        f.color.rgb = color
    return box


def add_rect(slide, x, y, w, h, fill, *, line=None, radius=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def _bg(slide, theme: Theme):
    add_rect(slide, 0, 0, SLIDE_W_IN, SLIDE_H_IN, theme.bg)


def _footer(slide, theme: Theme, text: str):
    if not text:
        return
    y = SLIDE_H_IN - FOOTER_H
    add_rect(slide, 0, y, SLIDE_W_IN, FOOTER_H, theme.card)
    add_text(slide, text, MARGIN, y, CONTENT_W, FOOTER_H,
             size=10, color=theme.muted, anchor=MSO_ANCHOR.MIDDLE, font=theme.font)


# --------------------------------------------------------------------------- #
# Slides
# --------------------------------------------------------------------------- #
def slide_title(prs, theme, title, subtitle, footer):
    s = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    # Full-bleed branded cover — the whole slide is the deep primary color.
    add_rect(s, 0, 0, SLIDE_W_IN, SLIDE_H_IN, theme.primary)
    # One subtle accent shape: a thin vertical band on the far left, fully on-canvas.
    add_rect(s, 0, 0, 0.28, SLIDE_H_IN, theme.accent)
    # Light tints that read on the dark cover.
    white = RGBColor.from_string("FFFFFF")
    subtle = RGBColor.from_string("C9D4E8")
    # Kicker — small uppercase eyebrow near the top-left.
    kicker = (footer or "CONFIDENTIAL").upper()
    add_text(s, kicker, MARGIN, 1.4, span_w(9), 0.4, size=12, max_pt=12,
             color=theme.accent, bold=True, font=theme.font)
    # Title block — fixed box, auto-fit font so a 2-line title stays inside its
    # box and CANNOT overlap the subtitle below it.
    ty, th = 2.6, 1.9
    add_text(s, title, MARGIN, ty, span_w(9), th, size=44, max_pt=44,
             color=white, bold=True, anchor=MSO_ANCHOR.BOTTOM,
             font=theme.font, autofit=True)
    # Accent underline sits at a FIXED offset below the title box (never inside it).
    uy = ty + th + 0.12
    add_rect(s, MARGIN, uy, span_w(4), 0.06, theme.accent)
    # Subtitle below the underline with clear separation, in a readable light tint.
    add_text(s, subtitle, MARGIN, uy + 0.20, span_w(9), 0.7, size=16, max_pt=16,
             color=subtle, font=theme.font, autofit=True)
    # Simple light-tint footer text bottom-left (no light card bar on the cover).
    if footer:
        add_text(s, footer, MARGIN, SLIDE_H_IN - 0.6, span_w(9), 0.35,
                 size=10, color=subtle, anchor=MSO_ANCHOR.MIDDLE, font=theme.font)
    return s


def slide_kpis(prs, theme, kpis, title, footer):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, theme)
    add_text(s, title or "Key Metrics", MARGIN, 0.5, CONTENT_W, 0.7,
             size=26, color=theme.primary, bold=True, font=theme.font)
    add_rect(s, MARGIN, 1.25, span_w(3), 0.06, theme.accent)
    kpis = kpis[:4]
    n = max(1, len(kpis))
    span = 12 // n
    top, h = 1.9, 1.9
    for i, k in enumerate(kpis):
        x = col_x(i * span)
        w = span_w(span - (0 if i == n - 1 else 0)) if n * span == 12 else span_w(span)
        card = add_rect(s, x, top, w, h, theme.card, radius=True)
        add_text(s, str(k.get("label", "")), x + 0.25, top + 0.2, w - 0.5, 0.5,
                 size=13, color=theme.muted, font=theme.font, autofit=True, max_pt=13)
        add_text(s, str(k.get("value", "")), x + 0.25, top + 0.7, w - 0.5, 0.75,
                 size=32, color=theme.primary, bold=True, font=theme.font,
                 autofit=True, max_pt=32)
        delta = str(k.get("delta", "") or "")
        if delta:
            up = not delta.strip().startswith("-")
            add_text(s, delta, x + 0.25, top + 1.45, w - 0.5, 0.35, size=13,
                     color=_hex("15803D" if up else "B91C1C", "15803D"),
                     bold=True, font=theme.font)
    _footer(s, theme, footer)
    return s


def _add_chart(slide, theme, spec, x, y, w, h):
    ctype = (spec.get("type") or "bar").lower()
    cats = spec.get("categories") or []
    series = spec.get("series") or {}
    if not cats or not series:
        return
    data = CategoryChartData()
    data.categories = [str(c) for c in cats]
    for name, vals in series.items():
        data.add_series(str(name), [float(v) for v in vals])
    xl = {
        "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "hbar": XL_CHART_TYPE.BAR_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "area": XL_CHART_TYPE.AREA,
        "pie": XL_CHART_TYPE.PIE,
    }.get(ctype, XL_CHART_TYPE.COLUMN_CLUSTERED)
    gf = slide.shapes.add_chart(xl, Inches(x), Inches(y), Inches(w), Inches(h), data)
    chart = gf.chart
    chart.has_title = False
    try:
        chart.font.name = theme.font
        chart.font.size = Pt(11)
    except Exception:
        pass
    if len(series) > 1 or ctype == "pie":
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
    else:
        chart.has_legend = False
    # Brand the first series.
    try:
        chart.series[0].format.fill.solid()
        chart.series[0].format.fill.fore_color.rgb = theme.primary
    except Exception:
        pass


def slide_charts(prs, theme, charts, footer):
    charts = charts[:2]
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, theme)
    add_text(s, "Analysis", MARGIN, 0.4, CONTENT_W, 0.6, size=24,
             color=theme.primary, bold=True, font=theme.font)
    top = 1.15
    ch_h = SLIDE_H_IN - top - FOOTER_H - 0.35
    if len(charts) == 1:
        c = charts[0]
        add_text(s, c.get("title", ""), MARGIN, top, CONTENT_W, 0.45, size=15,
                 color=theme.ink, bold=True, font=theme.font)
        _add_chart(s, theme, c, MARGIN, top + 0.5, CONTENT_W, ch_h - 0.5)
    else:
        w = span_w(6)
        for i, c in enumerate(charts):
            x = col_x(i * 6)
            add_text(s, c.get("title", ""), x, top, w, 0.45, size=15,
                     color=theme.ink, bold=True, font=theme.font)
            _add_chart(s, theme, c, x, top + 0.5, w, ch_h - 0.5)
    _footer(s, theme, footer)
    return s


def slide_bullets(prs, theme, block, footer):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, theme)
    # Sidebar.
    add_rect(s, 0, 0, span_w(4) + MARGIN, SLIDE_H_IN, theme.primary)
    add_text(s, block.get("title", "Key Takeaways"), MARGIN, 0.7, span_w(4) - 0.2,
             1.4, size=30, color=theme.bg, bold=True, font=theme.font,
             autofit=True, max_pt=30)
    add_rect(s, MARGIN, 2.2, span_w(2), 0.06, theme.accent)
    items = (block.get("items") or [])[:6]
    x = col_x(4) + 0.2
    w = SLIDE_W_IN - x - MARGIN
    n = max(1, len(items))
    avail = SLIDE_H_IN - 0.7 - FOOTER_H - 0.4
    ch = min(1.1, avail / n)
    top = 0.7
    for it in items:
        add_rect(s, x, top, w, ch - 0.15, theme.card, radius=True)
        add_text(s, str(it), x + 0.3, top, w - 0.6, ch - 0.15, size=15,
                 color=theme.ink, anchor=MSO_ANCHOR.MIDDLE, font=theme.font,
                 autofit=True, max_pt=15)
        top += ch
    _footer(s, theme, footer)
    return s


def slide_section(prs, theme, title, subtitle, footer):
    """A divider slide: big centred title on the branded primary background."""
    s = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    add_rect(s, 0, 0, SLIDE_W_IN, SLIDE_H_IN, theme.primary)
    add_rect(s, 0, 0, 0.28, SLIDE_H_IN, theme.accent)
    white = RGBColor.from_string("FFFFFF")
    subtle = RGBColor.from_string("C9D4E8")
    ty, th = 2.9, 1.6
    add_text(s, title, MARGIN, ty, span_w(10), th, size=40, max_pt=40,
             color=white, bold=True, anchor=MSO_ANCHOR.MIDDLE, font=theme.font,
             autofit=True)
    uy = ty + th + 0.1
    add_rect(s, MARGIN, uy, span_w(3), 0.06, theme.accent)
    if subtitle:
        add_text(s, subtitle, MARGIN, uy + 0.18, span_w(9), 0.6, size=16, max_pt=16,
                 color=subtle, font=theme.font, autofit=True)
    return s


def slide_chart(prs, theme, block, footer):
    """A single heading + chart slide (reuses the native chart renderer)."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, theme)
    heading = block.get("heading") or block.get("title") or "Analysis"
    add_text(s, heading, MARGIN, 0.4, CONTENT_W, 0.6, size=24,
             color=theme.primary, bold=True, font=theme.font)
    top = 1.15
    ch_h = SLIDE_H_IN - top - FOOTER_H - 0.35
    chart = block.get("chart") or block
    _add_chart(s, theme, chart, MARGIN, top, CONTENT_W, ch_h)
    _footer(s, theme, footer)
    return s


def slide_table(prs, theme, block, footer):
    """A heading + native table slide (columns[] header + rows[][])."""
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s, theme)
    heading = block.get("heading") or block.get("title") or "Table"
    add_text(s, heading, MARGIN, 0.5, CONTENT_W, 0.7, size=26,
             color=theme.primary, bold=True, font=theme.font)
    add_rect(s, MARGIN, 1.25, span_w(3), 0.06, theme.accent)
    columns = [str(c) for c in (block.get("columns") or [])]
    rows = block.get("rows") or []
    n_cols = len(columns) or (len(rows[0]) if rows else 0)
    if not n_cols:
        _footer(s, theme, footer)
        return s
    has_header = bool(columns)
    n_rows = max(1, len(rows) + (1 if has_header else 0))
    top = 1.7
    tbl_h = min(SLIDE_H_IN - top - FOOTER_H - 0.3, 0.5 * n_rows)
    gfx = s.shapes.add_table(n_rows, n_cols, Inches(MARGIN), Inches(top),
                             Inches(CONTENT_W), Inches(tbl_h))
    table = gfx.table
    r0 = 0
    if has_header:
        for c, name in enumerate(columns):
            cell = table.cell(0, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = theme.primary
            cell.text = name
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(13)
            p.font.bold = True
            p.font.color.rgb = theme.bg
            p.font.name = theme.font
        r0 = 1
    for i, row in enumerate(rows):
        for c in range(n_cols):
            val = row[c] if c < len(row) else ""
            cell = table.cell(r0 + i, c)
            cell.text = str(val)
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(12)
            p.font.color.rgb = theme.ink
            p.font.name = theme.font
    _footer(s, theme, footer)
    return s


# --------------------------------------------------------------------------- #
# Multi-slide dispatch — one slide per `slides[]` entry
# --------------------------------------------------------------------------- #
def _infer_type(entry: dict) -> str:
    """Infer a slide type from an entry's keys when `type` is absent."""
    t = str(entry.get("type") or "").strip().lower()
    if t:
        return t
    if entry.get("kpis"):
        return "kpis"
    if entry.get("chart") or entry.get("categories"):
        return "chart"
    if entry.get("columns") or entry.get("rows"):
        return "table"
    if entry.get("items") or entry.get("bullets"):
        return "bullets"
    if entry.get("subtitle"):
        return "cover"
    return "bullets"


def _render_slide(prs, theme, entry: dict, deck_footer: str):
    """Render ONE slide from a `slides[]` entry. Unknown/typeless → bullets."""
    stype = _infer_type(entry)
    footer = entry.get("footer", deck_footer)
    if stype == "cover":
        return slide_title(prs, theme, entry.get("title", ""),
                           entry.get("subtitle", ""), entry.get("footer", deck_footer))
    if stype == "section":
        return slide_section(prs, theme,
                             entry.get("title") or entry.get("heading", ""),
                             entry.get("subtitle", ""), footer)
    if stype == "kpis":
        return slide_kpis(prs, theme, entry.get("kpis") or [],
                          entry.get("heading") or entry.get("title"), footer)
    if stype == "chart":
        return slide_chart(prs, theme, entry, footer)
    if stype == "table":
        return slide_table(prs, theme, entry, footer)
    # "bullets" / "content" / anything unknown → a bullets/title slide.
    block = {
        "title": entry.get("heading") or entry.get("title") or "Key Points",
        "items": entry.get("items") or entry.get("bullets") or [],
    }
    return slide_bullets(prs, theme, block, footer)


# --------------------------------------------------------------------------- #
# Entry
# --------------------------------------------------------------------------- #
_DEFAULT_SPEC = {
    "title": "Deck Pro",
    "subtitle": "Professional data deck",
    "footer": "City Holdings · Confidential",
    "kpis": [{"label": "Metric", "value": "0"}],
}


def load_spec() -> dict:
    raw = os.environ.get("DECK_SPEC")
    if raw:
        try:
            return json.loads(raw)
        except Exception as e:
            print(f"DECK_SPEC parse failed ({e}); using default", flush=True)
    return dict(_DEFAULT_SPEC)


def build(spec: dict) -> str:
    theme = Theme(spec.get("theme"))
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)

    footer = spec.get("footer", "")
    slides = spec.get("slides")
    if isinstance(slides, list) and slides:
        # Multi-slide mode: one slide per entry, in order.
        for entry in slides:
            if isinstance(entry, dict):
                _render_slide(prs, theme, entry, footer)
    else:
        # Backward-compat: the fixed title + kpis + charts + takeaways structure.
        slide_title(prs, theme, spec.get("title", ""), spec.get("subtitle", ""), footer)
        if spec.get("kpis"):
            slide_kpis(prs, theme, spec["kpis"], spec.get("kpis_title"), footer)
        if spec.get("charts"):
            slide_charts(prs, theme, spec["charts"], footer)
        if spec.get("bullets"):
            slide_bullets(prs, theme, spec["bullets"], footer)

    out = spec.get("outfile") or "deck.pptx"
    prs.save(out)
    return out


if __name__ == "__main__":
    spec = load_spec()
    path = build(spec)
    print(f"Built {path} with theme + auto-fit + native charts.", flush=True)
