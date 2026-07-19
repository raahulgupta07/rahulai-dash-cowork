#!/usr/bin/env python3
"""docx-report — Claude-grade professional Word report renderer (file lane).

The MODEL decides structure and writes the analysis; this script renders a
polished, consulting-grade .docx: a cover page, executive summary, a KPI card
band, per-section prose with native charts (matplotlib PNG) and cleanly styled
tables, optional per-section takeaways, and a numbered recommendations block.

Reads SPEC (JSON) from the SPEC env var. Always writes report.docx to cwd and
never raises — malformed input degrades gracefully.

SPEC shape (all optional except title):
  {
    "title": str, "subtitle": str,
    "meta": {"prepared_by": str, "period": str, "dataset": str, ...},
    "exec_summary": str,                               # a real narrative paragraph
    "kpis": [{"label": str, "value": str, "delta": str, "dir": "up|down|flat"}],
    "sections": [{
       "heading": str, "body": str,                   # analysis prose, not a data dump
       "takeaway": str,                               # optional callout (blockquote)
       "chart": {"type": "bar|line|pie", "title": str,
                 "categories": [str], "series": [{"name": str, "values": [num]}],
                 "highlight": int | "highlight_category": str,
                 "unit": str},                        # optional axis unit hint
       "table": {"columns": [str], "rows": [[cell]]}
    }],
    "recommendations": [str]
  }
"""
import io
import os
import re
import json
import colorsys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ---------------------------------------------------------------- brand tokens
ACCENT   = "C2541E"   # brand accent (terracotta)
INK      = "211B14"   # near-black text
MUTED    = "6F675C"   # secondary text
HAIRLINE = "E0DAD2"   # thin rules / borders
CARD_BG  = "FBFAF6"   # card / zebra fill
GREEN    = "2E7D5B"   # positive delta
RED      = "B4432B"   # negative delta
WHITE    = "FFFFFF"

C_ACCENT = RGBColor(0xC2, 0x54, 0x1E)
C_INK    = RGBColor(0x21, 0x1B, 0x14)
C_MUTED  = RGBColor(0x6F, 0x67, 0x5C)
C_GREEN  = RGBColor(0x2E, 0x7D, 0x5B)
C_RED    = RGBColor(0xB4, 0x43, 0x2B)
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)

# chart palette (accent + supporting neutrals)
CHART_PALETTE = ["#C2541E", "#5B6B79", "#C99A5B", "#7C9A92", "#9B6A62"]
CHART_MUTED   = "#5B6B79"
CHART_ACCENT  = "#C2541E"

# ── theme system (LLM-decided palette; falls back to the tokens above) ────────
# The constants above are the DEFAULT theme (terracotta family). An optional
# top-level SPEC "theme" object overlays them; values are hex-validated,
# contrast-guarded, and never fatal — a bad theme degrades to the default.
DEFAULT_THEME = {
    "accent": "C2541E", "ink": "211B14", "muted": "6F675C", "surface": "FFFFFF",
    "card": "FBFAF6", "hairline": "E0DAD2", "green": "2E7D5B", "red": "B4432B",
    "palette": ["C2541E", "5B6B79", "C99A5B", "7C9A92", "9B6A62"],
}
THEME_WARNINGS = []
THEME_LABEL = "default"

_HEXCHARS = "0123456789abcdefABCDEF"


def _hx_parse(v):
    """'#0F4C81'/'0f4c81'/'#abc' -> 'RRGGBB' uppercase, or None if not hex."""
    if not isinstance(v, str):
        return None
    t = v.strip().lstrip("#")
    if len(t) == 3 and all(c in _HEXCHARS for c in t):
        t = "".join(c * 2 for c in t)
    if len(t) == 6 and all(c in _HEXCHARS for c in t):
        return t.upper()
    return None


def _pal_parse(v):
    if not isinstance(v, (list, tuple)):
        return None
    out = []
    for it in list(v)[:6]:
        h = _hx_parse(it)
        if h:
            out.append(h)
    return out or None


def _rgb_t(hx):
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def _hex_t(r, g, b):
    def c(x):
        return max(0, min(255, int(round(x))))
    return "%02X%02X%02X" % (c(r), c(g), c(b))


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _lum(hx):
    r, g, b = _rgb_t(hx)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _mix(a, b, t):
    r1, g1, b1 = _rgb_t(a)
    r2, g2, b2 = _rgb_t(b)
    return _hex_t(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _fix_contrast(fg, bg, target):
    """Lighten/darken fg toward the far end until it clears `target` on bg."""
    if _contrast(fg, bg) >= target:
        return fg
    toward = "000000" if _lum(bg) > 0.5 else "FFFFFF"
    best = fg
    for i in range(1, 21):
        cand = _mix(fg, toward, i * 0.06)
        if _contrast(cand, bg) >= target:
            return cand
        best = cand
    return best


def _derive_palette(accent):
    """Accent + 4 muted companions via colorsys. palette[1] is a low-chroma
    neutral (the de-emphasis / non-highlight color); [2..4] are muted, hue-
    rotated companions for multi-series variety."""
    r, g, b = _rgb_t(accent)
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    sr, sg, sb = colorsys.hls_to_rgb(h, min(0.55, max(0.42, l or 0.46)), 0.16)
    pal = [accent, _hex_t(sr * 255, sg * 255, sb * 255)]
    for dh in (0.33, 0.58, 0.83):
        nh = (h + dh) % 1.0
        ns = max(0.20, min(0.42, s * 0.55))
        rr, gg, bb = colorsys.hls_to_rgb(nh, 0.52, ns)
        pal.append(_hex_t(rr * 255, gg * 255, bb * 255))
    return pal


def _build_theme(spec):
    """Resolve a theme dict of hex tokens; record warnings + a QA label.

    No valid custom keys -> defaults unchanged (byte-identical output).
    """
    warnings = []
    theme = dict(DEFAULT_THEME)
    theme["palette"] = list(DEFAULT_THEME["palette"])
    st = spec.get("theme") if isinstance(spec, dict) else None
    custom = []
    if isinstance(st, dict):
        for key in ("accent", "ink", "muted", "surface", "card", "hairline"):
            if key in st:
                h = _hx_parse(st[key])
                if h:
                    theme[key] = h
                    custom.append(key)
                else:
                    warnings.append("theme.%s invalid (%r) -> kept default"
                                    % (key, st[key]))
        if "palette" in st:
            p = _pal_parse(st["palette"])
            if p:
                theme["palette"] = p
                custom.append("palette")
            else:
                warnings.append("theme.palette invalid (%r) -> kept default"
                                % (st["palette"],))
    is_custom = bool(custom)
    if is_custom:
        theme["ink"] = _fix_contrast(theme["ink"], theme["surface"], 4.5)
        theme["accent"] = _fix_contrast(theme["accent"], theme["surface"], 2.5)
        if theme["card"].upper() == theme["surface"].upper():
            theme["card"] = _mix(theme["card"], theme["ink"], 0.04)
        # semantic delta colors stay green/red but must read on the surface
        theme["green"] = _fix_contrast(theme["green"], theme["surface"], 4.5)
        theme["red"] = _fix_contrast(theme["red"], theme["surface"], 4.5)
        if "palette" not in custom:
            theme["palette"] = _derive_palette(theme["accent"])
    label = ("custom(accent #%s)" % theme["accent"]) if is_custom else "default"
    return theme, warnings, label


def _rgb(hx):
    r, g, b = _rgb_t(hx)
    return RGBColor(r, g, b)


def _apply_theme(spec):
    """Resolve the theme and rebind module-level color tokens (hex + RGBColor)."""
    global ACCENT, INK, MUTED, HAIRLINE, CARD_BG, GREEN, RED
    global C_ACCENT, C_INK, C_MUTED, C_GREEN, C_RED
    global CHART_PALETTE, CHART_MUTED, CHART_ACCENT
    global THEME_WARNINGS, THEME_LABEL
    theme, warnings, label = _build_theme(spec)
    ACCENT = theme["accent"]; INK = theme["ink"]; MUTED = theme["muted"]
    HAIRLINE = theme["hairline"]; CARD_BG = theme["card"]
    GREEN = theme["green"]; RED = theme["red"]
    C_ACCENT = _rgb(ACCENT); C_INK = _rgb(INK); C_MUTED = _rgb(MUTED)
    C_GREEN = _rgb(GREEN); C_RED = _rgb(RED)
    pal = theme["palette"]
    CHART_PALETTE = ["#" + h for h in pal]
    CHART_ACCENT = "#" + theme["accent"]
    CHART_MUTED = "#" + (pal[1] if len(pal) > 1 else theme["accent"])
    THEME_WARNINGS = warnings
    THEME_LABEL = label


_warnings = []


def warn(msg):
    _warnings.append(msg)


# ------------------------------------------------------------------- spec load
def load_spec():
    raw = os.environ.get("SPEC") or os.environ.get("DECK_SPEC") or ""
    if not raw.strip():
        return {"title": os.environ.get("SKILL_TITLE", "Report"), "sections": []}
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return {"title": "Report", "sections": [{"heading": "Note",
                    "body": str(data)[:2000]}]}
        return data
    except Exception:
        return {"title": "Report", "sections": [{"heading": "Note", "body": raw[:2000]}]}


def S(v, default=""):
    """Coerce anything to a clean string."""
    if v is None:
        return default
    if isinstance(v, str):
        return v
    try:
        return str(v)
    except Exception:
        return default


# --------------------------------------------------------------- number helpers
_NUM_RE = re.compile(r"^\s*[-+]?[$€£₹]?\s*[\d,]*\.?\d+\s*[%KkMmBbTt]?\s*$")


def _parse_number(text):
    """Return float if `text` looks numeric (after stripping , % $ B/M/K), else None."""
    if isinstance(text, (int, float)):
        return float(text)
    if not isinstance(text, str):
        return None
    t = text.strip()
    if not t or not _NUM_RE.match(t):
        return None
    mult = 1.0
    tl = t.lower()
    if tl.endswith("%"):
        tl = tl[:-1]
    elif tl.endswith("k"):
        mult, tl = 1e3, tl[:-1]
    elif tl.endswith("m"):
        mult, tl = 1e6, tl[:-1]
    elif tl.endswith("b"):
        mult, tl = 1e9, tl[:-1]
    elif tl.endswith("t"):
        mult, tl = 1e12, tl[:-1]
    tl = re.sub(r"[,$€£₹\s]", "", tl)
    try:
        return float(tl) * mult
    except Exception:
        return None


def _fmt_cell(v):
    """Render a table cell value: keep provided strings, pretty-print bare numbers."""
    if isinstance(v, bool):
        return S(v)
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return f"{int(v):,}"
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return S(v)


def _short_num(v):
    """49_000_000_000 -> '49B'; magnitude-aware compact label."""
    try:
        v = float(v)
    except Exception:
        return S(v)
    a = abs(v)
    for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            q = v / div
            return (f"{q:.0f}{suf}" if abs(q) >= 10 or q == int(q) else f"{q:.1f}{suf}")
    if a >= 100 or v == int(v):
        return f"{int(round(v)):,}"
    return f"{v:.1f}"


# ------------------------------------------------------------- oxml low-level
def _set_shading(el, fill):
    """Apply solid fill to a cell (w:tc) or paragraph (w:p) properties element."""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    el.append(shd)


def shade_cell(cell, fill):
    _set_shading(cell._tc.get_or_add_tcPr(), fill)


def shade_paragraph(paragraph, fill):
    _set_shading(paragraph._p.get_or_add_pPr(), fill)


def _border_edge(parent, tag, sz, color, val="single", space="0"):
    e = OxmlElement(tag)
    e.set(qn("w:val"), val)
    e.set(qn("w:sz"), str(sz))          # eighths of a point
    e.set(qn("w:space"), str(space))
    e.set(qn("w:color"), color)
    parent.append(e)


def cell_borders(cell, edges, sz=4, color=HAIRLINE):
    """edges: subset of {'top','bottom','left','right'}."""
    tcPr = cell._tc.get_or_add_tcPr()
    existing = tcPr.find(qn("w:tcBorders"))
    if existing is not None:
        tcPr.remove(existing)
    tb = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        if edge in edges:
            _border_edge(tb, "w:" + edge, sz, color)
    tcPr.append(tb)


def paragraph_bottom_rule(paragraph, sz=8, color=ACCENT, space="4"):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    _border_edge(pbdr, "w:bottom", sz, color, space=space)
    pPr.append(pbdr)


def paragraph_left_rule(paragraph, sz=24, color=ACCENT, space="8"):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    _border_edge(pbdr, "w:left", sz, color, space=space)
    pPr.append(pbdr)


def set_cell_margins(cell, top=60, bottom=60, left=120, right=120):
    """Cell inner margins in twips (1/20 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for edge, val in (("top", top), ("bottom", bottom), ("start", left),
                      ("end", right), ("left", left), ("right", right)):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:w"), str(val))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tcPr.append(m)


def set_row_height(row, pts, exact=True):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(int(pts * 20)))
    h.set(qn("w:hRule"), "exact" if exact else "atLeast")
    trPr.append(h)


def cell_valign(cell, val="center"):
    tcPr = cell._tc.get_or_add_tcPr()
    va = OxmlElement("w:vAlign")
    va.set(qn("w:val"), val)
    tcPr.append(va)


def add_field(paragraph, instr, align=None):
    """Insert a Word field (e.g. PAGE) so page numbers stay live."""
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    run.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    run.append(t)
    fld.append(run)
    paragraph._p.append(fld)
    if align is not None:
        paragraph.alignment = align


# ---------------------------------------------------------------- style setup
def _mk_para_style(doc, name, *, size, bold=False, color=None, font="Calibri",
                   space_before=0, space_after=6, line=1.35, upper_track=None):
    styles = doc.styles
    try:
        st = styles[name]
    except KeyError:
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = styles["Normal"]
    f = st.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    if color is not None:
        f.color.rgb = color
    pf = st.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    # keep east-asian font in sync so it doesn't fall back oddly
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)
    return st


def build_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = C_INK
    npf = normal.paragraph_format
    npf.line_spacing = 1.35
    npf.space_after = Pt(6)

    _mk_para_style(doc, "BrandH1", size=16, bold=True, color=C_INK,
                   space_before=18, space_after=6, line=1.1)
    _mk_para_style(doc, "BrandH2", size=12.5, bold=True, color=C_ACCENT,
                   space_before=12, space_after=4, line=1.15)
    _mk_para_style(doc, "BrandBody", size=10.5, color=C_INK,
                   space_before=0, space_after=6, line=1.35)
    _mk_para_style(doc, "BrandKicker", size=8.5, bold=True, color=C_MUTED,
                   space_before=0, space_after=4, line=1.0)
    _mk_para_style(doc, "BrandTakeaway", size=10.5, bold=True, color=C_INK,
                   space_before=4, space_after=8, line=1.3)
    _mk_para_style(doc, "BrandFooter", size=8, color=C_MUTED,
                   space_before=0, space_after=0, line=1.0)
    _mk_para_style(doc, "BrandTOC", size=11, color=C_INK,
                   space_before=0, space_after=6, line=1.2)


# --------------------------------------------------------------- heading emit
def add_h1(doc, text):
    p = doc.add_paragraph(style="BrandH1")
    p.add_run(S(text))
    paragraph_bottom_rule(p, sz=6, color=ACCENT, space="6")
    return p


def add_h2(doc, text):
    p = doc.add_paragraph(style="BrandH2")
    p.add_run(S(text))
    return p


def add_body(doc, text):
    p = doc.add_paragraph(style="BrandBody")
    p.add_run(S(text))
    return p


def add_takeaway(doc, text):
    p = doc.add_paragraph(style="BrandTakeaway")
    run = p.add_run("Takeaway  ")
    run.font.color.rgb = C_ACCENT
    run.bold = True
    run.font.size = Pt(9)
    p.add_run(S(text))
    shade_paragraph(p, CARD_BG)
    paragraph_left_rule(p, sz=24, color=ACCENT, space="10")
    pf = p.paragraph_format
    pf.left_indent = Pt(10)
    pf.right_indent = Pt(6)
    return p


# ---------------------------------------------------------------- cover page
def build_cover(doc, spec):
    title = S(spec.get("title") or os.environ.get("SKILL_TITLE") or "Report")
    subtitle = S(spec.get("subtitle"))
    meta = spec.get("meta") if isinstance(spec.get("meta"), dict) else {}

    # top accent band (full content-width single cell)
    band = doc.add_table(rows=1, cols=1)
    band.autofit = False
    bc = band.rows[0].cells[0]
    shade_cell(bc, ACCENT)
    cell_borders(bc, set(), sz=0)
    set_row_height(band.rows[0], 12, exact=True)
    bc.paragraphs[0].text = ""

    for _ in range(4):
        doc.add_paragraph()

    k = doc.add_paragraph(style="BrandKicker")
    k.add_run("CITYAGENT INSIGHTS")

    tp = doc.add_paragraph(style="BrandBody")
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(title)
    tr.bold = True
    tr.font.size = Pt(30)
    tr.font.color.rgb = C_INK

    if subtitle:
        sp = doc.add_paragraph(style="BrandBody")
        sr = sp.add_run(subtitle)
        sr.font.size = Pt(12)
        sr.font.color.rgb = C_MUTED

    if meta:
        for _ in range(2):
            doc.add_paragraph()
        # clean 2-col label/value list, one full-width row per pair
        items = [(k, v) for k, v in meta.items() if v not in (None, "")]
        mt = doc.add_table(rows=0, cols=2)
        mt.allow_autofit = False
        for key, val in items[:10]:
            row = mt.add_row()
            lc, vc = row.cells
            lc.width = Inches(1.6)
            vc.width = Inches(4.9)
            set_cell_margins(lc, top=30, bottom=30, left=0, right=80)
            set_cell_margins(vc, top=30, bottom=30, left=0, right=0)
            cell_valign(lc, "top")
            lp = lc.paragraphs[0]
            lp.style = doc.styles["BrandBody"]
            lp.paragraph_format.space_after = Pt(2)
            lr = lp.add_run(S(key).replace("_", " ").upper())
            lr.font.size = Pt(7.5)
            lr.bold = True
            lr.font.color.rgb = C_MUTED
            # break long values on middle-dot separators for tidy wrapping
            vp = vc.paragraphs[0]
            vp.style = doc.styles["BrandBody"]
            vp.paragraph_format.space_after = Pt(2)
            valstr = S(val)
            parts = [seg.strip() for seg in re.split(r"\s*[·•|]\s*", valstr) if seg.strip()]
            if not parts:
                parts = [valstr]
            for i, seg in enumerate(parts):
                vr = vp.add_run(seg)
                vr.font.size = Pt(10)
                vr.font.color.rgb = C_INK
                if i < len(parts) - 1:
                    sep = vp.add_run("   ·   ")
                    sep.font.size = Pt(10)
                    sep.font.color.rgb = C_MUTED

    doc.add_page_break()


# ---------------------------------------------------------------- TOC page
def build_toc(doc, sections):
    named = [S(s.get("heading")) for s in sections
             if isinstance(s, dict) and s.get("heading")]
    if len(named) < 3:
        return
    add_h1(doc, "Contents")
    for name in named:
        p = doc.add_paragraph(style="BrandTOC")
        sq = p.add_run("■  ")
        sq.font.color.rgb = C_ACCENT
        sq.font.size = Pt(8)
        p.add_run(name)
    doc.add_page_break()


# ---------------------------------------------------------------- KPI band
def build_kpi_band(doc, kpis):
    cards = [k for k in kpis if isinstance(k, dict)][:5]
    if not cards:
        return
    t = doc.add_table(rows=1, cols=len(cards))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.allow_autofit = False
    total_w = Inches(6.5)
    cw = Emu(int(total_w) // len(cards))
    for i, k in enumerate(cards):
        cell = t.rows[0].cells[i]
        cell.width = cw
        shade_cell(cell, CARD_BG)
        cell_borders(cell, {"top", "bottom", "left", "right"}, sz=4, color=HAIRLINE)
        set_cell_margins(cell, top=140, bottom=140, left=140, right=140)
        cell_valign(cell, "top")

        lp = cell.paragraphs[0]
        lp.style = doc.styles["BrandBody"]
        lp.paragraph_format.space_after = Pt(4)
        lr = lp.add_run(S(k.get("label")).upper())
        lr.font.size = Pt(7.5)
        lr.bold = True
        lr.font.color.rgb = C_MUTED

        vp = cell.add_paragraph(style="BrandBody")
        vp.paragraph_format.space_after = Pt(2)
        vr = vp.add_run(S(k.get("value")))
        vr.font.size = Pt(20)
        vr.bold = True
        vr.font.color.rgb = C_INK

        delta = S(k.get("delta"))
        if delta:
            direction = S(k.get("dir")).lower()
            dp = cell.add_paragraph(style="BrandBody")
            dp.paragraph_format.space_after = Pt(0)
            arrow = "▲ " if direction == "up" else ("▼ " if direction == "down" else "")
            dr = dp.add_run(arrow + delta)
            dr.font.size = Pt(8.5)
            dr.bold = True
            dr.font.color.rgb = (C_GREEN if direction == "up"
                                 else C_RED if direction == "down" else C_MUTED)
    doc.add_paragraph()


# ---------------------------------------------------------------- charts
def _axis_formatter(max_abs):
    def fmt(v, _pos):
        if v == 0:
            return "0"
        return _short_num(v)
    return FuncFormatter(fmt)


def render_chart(chart):
    try:
        ctype = S(chart.get("type") or "bar").lower()
        cats = [S(c) for c in (chart.get("categories") or [])]
        series = [s for s in (chart.get("series") or []) if isinstance(s, dict)]
        if not series:
            return None

        _ink, _muted = "#" + INK, "#" + MUTED
        plt.rcParams.update({"font.size": 9, "axes.edgecolor": _ink,
                             "text.color": _ink, "axes.labelcolor": _ink,
                             "xtick.color": _muted, "ytick.color": _muted})
        fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=200)

        # resolve highlight index
        hl = chart.get("highlight")
        hlcat = chart.get("highlight_category")
        hl_idx = None
        if isinstance(hl, int):
            hl_idx = hl
        elif hlcat is not None and S(hlcat) in cats:
            hl_idx = cats.index(S(hlcat))

        if ctype == "pie":
            vals = [abs(float(x)) for x in (series[0].get("values") or [])
                    if isinstance(x, (int, float))]
            if not vals:
                plt.close(fig)
                return None
            ax.pie(vals, labels=cats[:len(vals)], autopct="%1.0f%%",
                   colors=CHART_PALETTE, startangle=90,
                   textprops={"fontsize": 8, "color": _ink},
                   wedgeprops={"linewidth": 1, "edgecolor": "white"})
            ax.axis("equal")

        elif ctype == "line":
            x = list(range(len(cats)))
            all_vals = []
            for i, s in enumerate(series):
                yv = [float(v) if isinstance(v, (int, float)) else 0.0
                      for v in (s.get("values") or [])]
                all_vals += [abs(v) for v in yv]
                color = CHART_PALETTE[i % len(CHART_PALETTE)]
                ax.plot(x[:len(yv)], yv, marker="o", markersize=4, linewidth=2.2,
                        color=color, label=S(s.get("name")) or f"Series {i+1}",
                        zorder=3)
                if i == 0:
                    ax.fill_between(x[:len(yv)], yv, min(yv + [0]),
                                    color=color, alpha=0.10, zorder=1)
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
            ax.grid(axis="y", alpha=0.18, linewidth=0.8)
            if all_vals:
                ax.yaxis.set_major_formatter(_axis_formatter(max(all_vals)))
            if len(series) > 1:
                ax.legend(fontsize=8, frameon=False, loc="best")
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)

        else:  # bar (grouped or single with highlight)
            n = len(series)
            x = list(range(len(cats)))
            all_vals = []
            if n == 1:
                yv = [float(v) if isinstance(v, (int, float)) else 0.0
                      for v in (series[0].get("values") or [])]
                all_vals += [abs(v) for v in yv]
                if hl_idx is not None:
                    colors = [CHART_ACCENT if j == hl_idx else CHART_MUTED
                              for j in range(len(yv))]
                else:
                    colors = [CHART_ACCENT] * len(yv)
                bars = ax.bar(x[:len(yv)], yv, width=0.62, color=colors, zorder=3)
                if len(yv) <= 13:
                    for b, v in zip(bars, yv):
                        ax.annotate(_short_num(v), (b.get_x() + b.get_width() / 2,
                                    b.get_height()), ha="center", va="bottom",
                                    fontsize=7.5, color=_ink,
                                    xytext=(0, 2), textcoords="offset points")
            else:
                w = 0.8 / max(n, 1)
                for i, s in enumerate(series):
                    yv = [float(v) if isinstance(v, (int, float)) else 0.0
                          for v in (s.get("values") or [])]
                    all_vals += [abs(v) for v in yv]
                    off = [xi + (i - (n - 1) / 2) * w for xi in x[:len(yv)]]
                    ax.bar(off, yv, width=w,
                           color=CHART_PALETTE[i % len(CHART_PALETTE)],
                           label=S(s.get("name")) or f"Series {i+1}", zorder=3)
                ax.legend(fontsize=8, frameon=False, loc="best")
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
            ax.grid(axis="y", alpha=0.18, linewidth=0.8)
            if all_vals:
                ax.yaxis.set_major_formatter(_axis_formatter(max(all_vals)))
                ax.set_ylim(top=max(all_vals) * 1.16)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)

        if chart.get("title"):
            ax.set_title(S(chart["title"]), fontsize=10.5, color=_ink,
                         loc="left", pad=10, fontweight="bold")

        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception as e:
        warn(f"chart render failed: {e}")
        try:
            plt.close("all")
        except Exception:
            pass
        return None


# ---------------------------------------------------------------- tables
def build_section_table(doc, tbl):
    cols = [S(c) for c in (tbl.get("columns") or [])]
    rows = [r for r in (tbl.get("rows") or []) if isinstance(r, (list, tuple))]
    if not cols:
        return
    ncol = len(cols)

    capped = rows[:25]
    overflow = len(rows) - len(capped)

    # numeric column detection: >60% of body cells parse as numbers
    numeric = [False] * ncol
    for c in range(ncol):
        vals = [row[c] for row in capped if c < len(row)]
        if not vals:
            continue
        hits = sum(1 for v in vals if _parse_number(v if not isinstance(v, str)
                                                     else v) is not None)
        numeric[c] = hits >= max(1, int(0.6 * len(vals)))
    numeric[0] = False  # first column always left-aligned (labels)

    t = doc.add_table(rows=1, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.allow_autofit = True

    # header row: ink fill, white bold
    hdr = t.rows[0]
    set_row_height(hdr, 22, exact=False)
    for i, name in enumerate(cols):
        c = hdr.cells[i]
        shade_cell(c, INK)
        cell_borders(c, {"bottom"}, sz=4, color=HAIRLINE)
        set_cell_margins(c, top=60, bottom=60, left=110, right=110)
        cell_valign(c, "center")
        p = c.paragraphs[0]
        p.style = doc.styles["BrandBody"]
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if numeric[i] else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(name)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = C_WHITE

    for ridx, row in enumerate(capped):
        cells = t.add_row().cells
        zebra = (ridx % 2 == 1)
        for i in range(ncol):
            c = cells[i]
            if zebra:
                shade_cell(c, CARD_BG)
            cell_borders(c, {"bottom"}, sz=2, color=HAIRLINE)
            set_cell_margins(c, top=50, bottom=50, left=110, right=110)
            cell_valign(c, "center")
            p = c.paragraphs[0]
            p.style = doc.styles["BrandBody"]
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if numeric[i] else WD_ALIGN_PARAGRAPH.LEFT
            val = row[i] if i < len(row) else ""
            r = p.add_run(_fmt_cell(val))
            r.font.size = Pt(9.5)
            r.font.color.rgb = C_INK

    if overflow > 0:
        note = doc.add_paragraph(style="BrandBody")
        note.paragraph_format.space_before = Pt(2)
        nr = note.add_run(f"+{overflow} more row{'s' if overflow != 1 else ''} not shown")
        nr.font.size = Pt(8.5)
        nr.italic = True
        nr.font.color.rgb = C_MUTED
    doc.add_paragraph()


# ---------------------------------------------------------------- footer
def build_footer(doc, title):
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True
    footer = sec.footer
    footer.is_linked_to_previous = False

    p = footer.paragraphs[0]
    p.style = doc.styles["BrandFooter"]
    paragraph_bottom_rule_top(p)  # hairline above footer content
    # tab stops: left title, right page number
    pf = p.paragraph_format
    pf.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
    lr = p.add_run(title)
    lr.font.size = Pt(8)
    lr.font.color.rgb = C_MUTED
    p.add_run("\t")
    # "Page N" via field
    pr = p.add_run("Page ")
    pr.font.size = Pt(8)
    pr.font.color.rgb = C_MUTED
    add_field(p, "PAGE")

    # first-page footer stays empty (clean cover)
    fp = sec.first_page_footer
    fp.is_linked_to_previous = False
    if fp.paragraphs:
        fp.paragraphs[0].text = ""


def paragraph_bottom_rule_top(paragraph):
    """Hairline rule ABOVE the paragraph (top border) — used for footer."""
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    _border_edge(pbdr, "w:top", 4, HAIRLINE, space="4")
    pPr.append(pbdr)


# ---------------------------------------------------------------- QA
_PLACEHOLDER_RE = re.compile(
    r"(?:\b(?:todo|lorem ipsum|lorem|xxx+|placeholder|tbd)\b)|(?:\[\s*insert)",
    re.IGNORECASE)


def run_qa(spec, chart_specs, chart_ok):
    issues = []
    # scan all text for placeholders
    blob_parts = [S(spec.get("title")), S(spec.get("subtitle")),
                  S(spec.get("exec_summary"))]
    for s in (spec.get("sections") or []):
        if isinstance(s, dict):
            blob_parts += [S(s.get("heading")), S(s.get("body")), S(s.get("takeaway"))]
    for r in (spec.get("recommendations") or []):
        blob_parts.append(S(r))
    blob = "\n".join(blob_parts)
    found = sorted(set(m.group(0).lower() for m in _PLACEHOLDER_RE.finditer(blob)))
    if found:
        issues.append(f"placeholder text: {', '.join(found)}")
    # chart coverage
    if chart_specs and chart_ok < chart_specs:
        issues.append(f"{chart_specs - chart_ok}/{chart_specs} chart(s) failed to render")
    for w in _warnings:
        issues.append(w)
    for w in THEME_WARNINGS:
        issues.append(w)
    summary = "clean" if not issues else "; ".join(issues)
    print(f"QA: {summary} theme={THEME_LABEL}")


# ---------------------------------------------------------------- main
def main():
    spec = load_spec()
    _apply_theme(spec)
    doc = Document()

    # page geometry: comfortable 1" margins
    sec = doc.sections[0]
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.0)
    sec.right_margin = Inches(1.0)

    build_styles(doc)
    title = S(spec.get("title") or os.environ.get("SKILL_TITLE") or "Report")

    build_footer(doc, title)
    build_cover(doc, spec)

    sections = [s for s in (spec.get("sections") or []) if isinstance(s, dict)]
    build_toc(doc, sections)

    es = S(spec.get("exec_summary"))
    if es:
        add_h1(doc, "Executive Summary")
        add_body(doc, es)

    if spec.get("kpis"):
        add_h1(doc, "Key Metrics")
        build_kpi_band(doc, spec["kpis"])

    chart_specs = 0
    chart_ok = 0
    for sec_spec in sections:
        heading = S(sec_spec.get("heading"))
        if heading:
            add_h1(doc, heading)
        body = S(sec_spec.get("body"))
        if body:
            add_body(doc, body)

        chart = sec_spec.get("chart")
        if isinstance(chart, dict) and (chart.get("series") or chart.get("categories")):
            chart_specs += 1
            png = render_chart(chart)
            if png is not None:
                chart_ok += 1
                doc.add_picture(png, width=Inches(6.2))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                doc.paragraphs[-1].paragraph_format.space_after = Pt(6)
            else:
                warn(f"chart in section '{heading or '?'}' produced no image")

        tbl = sec_spec.get("table")
        if isinstance(tbl, dict) and tbl.get("columns"):
            build_section_table(doc, tbl)

        takeaway = S(sec_spec.get("takeaway"))
        if takeaway:
            add_takeaway(doc, takeaway)

    recs = spec.get("recommendations")
    if isinstance(recs, list) and recs:
        add_h1(doc, "Recommendations")
        for i, rrec in enumerate(recs, 1):
            text = S(rrec).strip()
            if not text:
                continue
            p = doc.add_paragraph(style="BrandBody")
            p.paragraph_format.left_indent = Pt(18)
            p.paragraph_format.space_after = Pt(6)
            num = p.add_run(f"{i}.  ")
            num.bold = True
            num.font.color.rgb = C_ACCENT
            # bold the first sentence if there's a clear split
            if ". " in text:
                lead, rest = text.split(". ", 1)
                br = p.add_run(lead + ". ")
                br.bold = True
                br.font.color.rgb = C_INK
                p.add_run(rest)
            else:
                p.add_run(text)

    doc.save("report.docx")
    run_qa(spec, chart_specs, chart_ok)
    print("WROTE report.docx")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # absolute last-resort: never leave without a file
        try:
            d = Document()
            d.add_paragraph("Report")
            d.add_paragraph(f"(render error: {e})")
            d.save("report.docx")
        except Exception:
            pass
        print(f"QA: fatal fallback ({e})")
        print("WROTE report.docx")
