#!/usr/bin/env python3
"""pdf-report — Claude-grade professional PDF report renderer (file lane).

The MODEL decides the structure and writes the analysis; this script renders a
designed, consulting-quality .pdf: a cover page, executive summary, a KPI card
band, per-section prose + native charts (matplotlib) + styled tables + accent
callouts, and a numbered recommendations block.

Reads SPEC (JSON) from the SPEC env var. Writes report.pdf to cwd, prints
"WROTE report.pdf". SPEC shape is identical to the sibling docx-report skill:

  {
    "title": str, "subtitle": str, "kicker": str,
    "meta": {"prepared_by": str, "period": str, "dataset": str, "confidence": str},
    "exec_summary": str,                              # a real narrative paragraph
    "kpis": [{"label": str, "value": str, "delta": str, "dir": "up|down|flat"}],
    "sections": [{
       "heading": str, "body": str,                  # analysis prose, not a dump
       "chart": {"type": "bar|line|pie", "title": str,
                 "categories": [str], "series": [{"name": str, "values": [num]}],
                 "highlight": int, "highlight_category": str},
       "table": {"columns": [str], "rows": [[cell]]},
       "takeaway": str
    }],
    "recommendations": [str]
  }

Design contract: it must NEVER raise on bad input. Every stage is fail-soft and
degrades to a still-valid PDF. Uses ONLY reportlab (platypus), matplotlib (Agg),
PIL and the stdlib. Built-in Helvetica family only (no TTF on the host).
"""
import io
import os
import re
import json
import colorsys
from xml.sax.saxutils import escape as _xml_escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, KeepTogether, HRFlowable, ListFlowable, ListItem, Flowable,
)

# ---- brand system -----------------------------------------------------------
ACCENT_HEX   = "#C2541E"
INK_HEX      = "#211B14"
MUTED_HEX    = "#6F675C"
HAIRLINE_HEX = "#E0DAD2"
CARD_HEX     = "#FBFAF6"
GREEN_HEX    = "#2E7D5B"
RED_HEX      = "#B4432B"

ACCENT   = colors.HexColor(ACCENT_HEX)
INK      = colors.HexColor(INK_HEX)
MUTED    = colors.HexColor(MUTED_HEX)
HAIRLINE = colors.HexColor(HAIRLINE_HEX)
CARD     = colors.HexColor(CARD_HEX)
GREEN    = colors.HexColor(GREEN_HEX)
RED      = colors.HexColor(RED_HEX)
WHITE    = colors.white

# chart palette (highlight-first): accent, slate, sand, sage, clay
CHART_PALETTE = ["#C2541E", "#5B6B79", "#C99A5B", "#7C9A92", "#9B6A62"]
CHART_MUTED   = "#5B6B79"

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


def _apply_theme(spec):
    """Resolve the theme and rebind module-level color tokens (hex + Color)."""
    global ACCENT_HEX, INK_HEX, MUTED_HEX, HAIRLINE_HEX, CARD_HEX
    global GREEN_HEX, RED_HEX
    global ACCENT, INK, MUTED, HAIRLINE, CARD, GREEN, RED
    global CHART_PALETTE, CHART_MUTED, THEME_WARNINGS, THEME_LABEL
    theme, warnings, label = _build_theme(spec)
    ACCENT_HEX = "#" + theme["accent"]; INK_HEX = "#" + theme["ink"]
    MUTED_HEX = "#" + theme["muted"]; HAIRLINE_HEX = "#" + theme["hairline"]
    CARD_HEX = "#" + theme["card"]
    GREEN_HEX = "#" + theme["green"]; RED_HEX = "#" + theme["red"]
    ACCENT = colors.HexColor(ACCENT_HEX); INK = colors.HexColor(INK_HEX)
    MUTED = colors.HexColor(MUTED_HEX); HAIRLINE = colors.HexColor(HAIRLINE_HEX)
    CARD = colors.HexColor(CARD_HEX)
    GREEN = colors.HexColor(GREEN_HEX); RED = colors.HexColor(RED_HEX)
    pal = theme["palette"]
    CHART_PALETTE = ["#" + h for h in pal]
    CHART_MUTED = "#" + (pal[1] if len(pal) > 1 else theme["accent"])
    THEME_WARNINGS = warnings
    THEME_LABEL = label


PAGE_W, PAGE_H = letter
MARGIN_X = 0.9 * inch
MARGIN_TB = 0.8 * inch
CONTENT_W = PAGE_W - 2 * MARGIN_X

BRAND_LINE = "CityAgent Analytics"

# placeholder tokens the model should never leave behind
_PLACEHOLDER_RE = re.compile(
    r"\{\{|\}\}|\[insert|\[todo|\bTODO\b|\bTBD\b|\bFIXME\b|\blorem ipsum\b|xxxx",
    re.IGNORECASE,
)


# ---- helpers ----------------------------------------------------------------
def _esc(s):
    """XML-escape untrusted text so stray < & > never break Paragraph markup."""
    return _xml_escape("" if s is None else str(s))


def _is_num(v):
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        t = v.strip().replace(",", "").replace("%", "").replace("$", "")
        if t.startswith("(") and t.endswith(")"):
            t = t[1:-1]
        try:
            float(t)
            return True
        except ValueError:
            return False
    return False


def _fmt_cell(v):
    if isinstance(v, bool):
        return "Yes" if v else "No"
    if isinstance(v, float):
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return "" if v is None else str(v)


def _mag(v):
    """Compact magnitude label: 49000000000 -> '49B', 1250 -> '1.3K'."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    a = abs(f)
    for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            n = f / div
            s = f"{n:.1f}".rstrip("0").rstrip(".")
            return f"{s}{suf}"
    if a == int(a):
        return f"{int(f):,}"
    return f"{f:,.1f}".rstrip("0").rstrip(".")


def _track(text):
    """Letter-spaced (tracked) uppercase kicker, word boundaries preserved.

    Letters are joined by a normal space; words by non-breaking spaces so that
    the wider word gap survives reportlab's whitespace collapsing. Returns
    ready-to-use Paragraph markup (already escaped).
    """
    words = str(text).upper().split()
    gap = "   "  # non-breaking: survives whitespace collapse
    # escape per character so multi-char entities (& -> &amp;) aren't split apart
    return gap.join(" ".join(_xml_escape(ch) for ch in w) for w in words)


def load_spec():
    raw = os.environ.get("SPEC") or os.environ.get("DECK_SPEC") or ""
    if not raw.strip():
        return {"title": os.environ.get("SKILL_TITLE", "Report"), "sections": []}
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("spec is not an object")
        return data
    except Exception:
        return {"title": "Report",
                "sections": [{"heading": "Note", "body": raw[:2000]}]}


# ---- paragraph styles -------------------------------------------------------
def build_styles():
    s = {}
    s["kicker"] = ParagraphStyle(
        "kicker", fontName="Helvetica", fontSize=9, textColor=MUTED,
        leading=12, spaceAfter=14)
    s["cover_title"] = ParagraphStyle(
        "cover_title", fontName="Helvetica-Bold", fontSize=28, textColor=INK,
        leading=32, spaceAfter=8)
    s["cover_sub"] = ParagraphStyle(
        "cover_sub", fontName="Helvetica", fontSize=12, textColor=MUTED,
        leading=17, spaceAfter=6)
    s["meta_label"] = ParagraphStyle(
        "meta_label", fontName="Helvetica-Bold", fontSize=7, textColor=MUTED,
        leading=10)
    s["meta_value"] = ParagraphStyle(
        "meta_value", fontName="Helvetica", fontSize=10, textColor=INK,
        leading=13)
    s["h1"] = ParagraphStyle(
        "h1", fontName="Helvetica-Bold", fontSize=15, textColor=INK,
        leading=18, spaceBefore=16, spaceAfter=3)
    s["h2"] = ParagraphStyle(
        "h2", fontName="Helvetica-Bold", fontSize=11.5, textColor=ACCENT,
        leading=15, spaceBefore=10, spaceAfter=3)
    s["body"] = ParagraphStyle(
        "body", fontName="Helvetica", fontSize=9.8, textColor=INK,
        leading=14.5, spaceAfter=7, alignment=TA_LEFT)
    s["kpi_label"] = ParagraphStyle(
        "kpi_label", fontName="Helvetica-Bold", fontSize=6.5, textColor=MUTED,
        leading=9)
    s["kpi_value"] = ParagraphStyle(
        "kpi_value", fontName="Helvetica-Bold", fontSize=16, textColor=INK,
        leading=19, spaceBefore=3, spaceAfter=1)
    s["kpi_delta"] = ParagraphStyle(
        "kpi_delta", fontName="Helvetica-Bold", fontSize=7.5, leading=10)
    s["take_label"] = ParagraphStyle(
        "take_label", fontName="Helvetica-Bold", fontSize=7, textColor=ACCENT,
        leading=10, spaceAfter=2)
    s["take_body"] = ParagraphStyle(
        "take_body", fontName="Helvetica", fontSize=9.3, textColor=INK,
        leading=13.5)
    s["cell"] = ParagraphStyle(
        "cell", fontName="Helvetica", fontSize=8.5, textColor=INK, leading=11)
    s["cell_r"] = ParagraphStyle(
        "cell_r", parent=s["cell"], alignment=TA_RIGHT)
    s["cell_head"] = ParagraphStyle(
        "cell_head", fontName="Helvetica-Bold", fontSize=8.5, textColor=WHITE,
        leading=11)
    s["cell_head_r"] = ParagraphStyle(
        "cell_head_r", parent=s["cell_head"], alignment=TA_RIGHT)
    s["table_note"] = ParagraphStyle(
        "table_note", fontName="Helvetica-Oblique", fontSize=7.5,
        textColor=MUTED, leading=10, spaceBefore=3)
    s["rec"] = ParagraphStyle(
        "rec", fontName="Helvetica", fontSize=9.8, textColor=INK, leading=14.5)
    return s


# ---- page furniture (canvas callbacks) --------------------------------------
def _cover_canvas(canvas, doc):
    canvas.saveState()
    # full-width top accent band
    canvas.setFillColor(ACCENT)
    canvas.rect(0, PAGE_H - 0.5 * inch, PAGE_W, 0.5 * inch, fill=1, stroke=0)
    # bottom-left brand line
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN_X, 0.55 * inch, BRAND_LINE)
    canvas.restoreState()


def _content_canvas(canvas, doc):
    canvas.saveState()
    header = getattr(doc, "_header_title", "")
    # header: running title + hairline under
    if header:
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN_X, PAGE_H - 0.55 * inch, header)
    canvas.setStrokeColor(HAIRLINE)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_X, PAGE_H - 0.62 * inch, PAGE_W - MARGIN_X, PAGE_H - 0.62 * inch)
    # footer: hairline above + page number right
    canvas.line(MARGIN_X, 0.62 * inch, PAGE_W - MARGIN_X, 0.62 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(PAGE_W - MARGIN_X, 0.46 * inch, str(canvas.getPageNumber()))
    canvas.restoreState()


# ---- charts -----------------------------------------------------------------
def render_chart(chart, qa):
    """chart spec -> (BytesIO png, aspect) or None. Never raises."""
    try:
        ctype = (chart.get("type") or "bar").lower()
        cats = [str(c) for c in (chart.get("categories") or [])]
        series = [s for s in (chart.get("series") or []) if isinstance(s, dict)]
        if not series and ctype != "pie":
            return None
        plt.rcParams.update({
            "font.size": 8.5, "axes.edgecolor": MUTED_HEX,
            "text.color": INK_HEX, "axes.labelcolor": INK_HEX,
            "xtick.color": MUTED_HEX, "ytick.color": MUTED_HEX,
        })
        fig, ax = plt.subplots(figsize=(6.4, 3.0), dpi=200)

        # highlight resolution (index or category name)
        hi = chart.get("highlight")
        hc = chart.get("highlight_category")
        if hi is None and hc is not None and hc in cats:
            hi = cats.index(hc)
        try:
            hi = int(hi) if hi is not None else None
        except (TypeError, ValueError):
            hi = None

        if ctype == "pie":
            vals = (series[0].get("values") if series else None) or chart.get("values") or []
            vals = [abs(float(v)) for v in vals if _is_num(v)]
            if not vals:
                plt.close(fig)
                return None
            cols = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(vals))]
            ax.pie(vals, labels=cats[:len(vals)] or None, autopct="%1.0f%%",
                   colors=cols, textprops={"fontsize": 8, "color": INK_HEX},
                   wedgeprops={"edgecolor": "white", "linewidth": 1})
            ax.set_aspect("equal")

        elif ctype == "line":
            x = list(range(len(cats)))
            for i, s in enumerate(series):
                vals = [float(v) if _is_num(v) else 0.0 for v in (s.get("values") or [])]
                color = CHART_PALETTE[i % len(CHART_PALETTE)]
                ax.plot(x[:len(vals)], vals, marker="o", markersize=4,
                        linewidth=2.2, color=color,
                        label=s.get("name") or f"Series {i+1}")
                if len(series) == 1:
                    ax.fill_between(x[:len(vals)], vals, min(vals + [0]),
                                    color=color, alpha=0.10)
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _mag(v)))
            ax.grid(axis="y", alpha=0.18)
            if len(series) > 1:
                ax.legend(fontsize=8, frameon=False, loc="best")

        else:  # bar (grouped)
            n = len(series)
            x = list(range(len(cats)))
            w = 0.8 / max(n, 1)
            single = (n == 1)
            for i, s in enumerate(series):
                vals = [float(v) if _is_num(v) else 0.0 for v in (s.get("values") or [])]
                off = [xi + (i - (n - 1) / 2) * w for xi in x[:len(vals)]]
                if single:
                    if hi is not None and 0 <= hi < len(vals):
                        bar_cols = [ACCENT_HEX if j == hi else CHART_MUTED
                                    for j in range(len(vals))]
                    else:
                        bar_cols = ACCENT_HEX
                    bars = ax.bar(off, vals, width=w, color=bar_cols)
                else:
                    bars = ax.bar(off, vals, width=w,
                                  color=CHART_PALETTE[i % len(CHART_PALETTE)],
                                  label=s.get("name") or f"Series {i+1}")
                # value labels for readable category counts
                if single and len(vals) <= 13:
                    for rect, v in zip(bars, vals):
                        ax.annotate(_mag(v), (rect.get_x() + rect.get_width() / 2,
                                    rect.get_height()),
                                    ha="center", va="bottom", fontsize=7.5,
                                    color=INK_HEX, xytext=(0, 2),
                                    textcoords="offset points")
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _mag(v)))
            ax.grid(axis="y", alpha=0.18)
            ax.margins(y=0.15)
            if n > 1:
                ax.legend(fontsize=8, frameon=False, loc="best")

        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(HAIRLINE_HEX)
        title = chart.get("title")
        if title:
            ax.set_title(str(title), fontsize=10, color=INK_HEX, loc="left",
                         pad=10, fontweight="bold")
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        try:
            iw, ih = ImageReader(buf).getSize()
            aspect = ih / iw
        except Exception:
            aspect = 3.0 / 6.4
        buf.seek(0)
        qa["charts_ok"] += 1
        return buf, aspect
    except Exception:
        try:
            plt.close("all")
        except Exception:
            pass
        qa["charts_failed"] += 1
        return None


# ---- component builders -----------------------------------------------------
def h1_block(text, styles, extra=None):
    """Heading + accent underline rule, kept with following flowables."""
    flow = [
        Paragraph(_esc(text), styles["h1"]),
        HRFlowable(width=40, thickness=2, color=ACCENT, spaceBefore=2,
                   spaceAfter=8, hAlign="LEFT"),
    ]
    if extra:
        flow.extend(extra)
    return KeepTogether(flow)


def cover_flowables(spec, styles):
    flow = [Spacer(1, 1.3 * inch)]
    meta = spec.get("meta")
    meta = meta if isinstance(meta, dict) else {}
    kicker = spec.get("kicker") or meta.get("prepared_by") or "CityAgent Analytics"
    flow.append(Paragraph(_track(kicker), styles["kicker"]))
    flow.append(Paragraph(_esc(spec.get("title") or "Report"), styles["cover_title"]))
    if spec.get("subtitle"):
        flow.append(Paragraph(_esc(spec["subtitle"]), styles["cover_sub"]))
    flow.append(Spacer(1, 0.28 * inch))
    flow.append(HRFlowable(width=2.2 * inch, thickness=3, color=ACCENT,
                           hAlign="LEFT", spaceAfter=0))
    if meta:
        flow.append(Spacer(1, 0.55 * inch))
        rows = []
        for k, v in list(meta.items())[:6]:
            rows.append([
                Paragraph(_esc(str(k).replace("_", " ").upper()), styles["meta_label"]),
                Paragraph(_esc(v), styles["meta_value"]),
            ])
        mt = Table(rows, colWidths=[1.7 * inch, 3.6 * inch], hAlign="LEFT")
        mt.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("LINEBELOW", (0, 0), (-1, -2), 0.4, HAIRLINE),
        ]))
        flow.append(mt)
    flow.append(PageBreak())
    return flow


def kpi_band(kpis, styles):
    cards = [k for k in kpis if isinstance(k, dict)][:4]
    if not cards:
        return None
    n = len(cards)
    cells = []
    for k in cards:
        d = str(k.get("delta") or "").strip()
        direction = (k.get("dir") or "").lower()
        if direction == "up":
            dcol, arrow = GREEN_HEX, "▲ "
        elif direction == "down":
            dcol, arrow = RED_HEX, "▼ "
        else:
            dcol, arrow = MUTED_HEX, ""
        inner = [
            Paragraph(_esc(str(k.get("label", "")).upper()), styles["kpi_label"]),
            Paragraph(_esc(k.get("value", "")), styles["kpi_value"]),
        ]
        if d:
            inner.append(Paragraph(
                f'<font color="{dcol}">{arrow}{_esc(d)}</font>', styles["kpi_delta"]))
        cells.append(inner)

    # interleave gutter columns for separated flat cards
    row = []
    widths = []
    gutter = 0.16 * inch
    card_w = (CONTENT_W - gutter * (n - 1)) / n
    style_cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]
    col = 0
    for i, cell in enumerate(cells):
        row.append(cell)
        widths.append(card_w)
        style_cmds += [
            ("BACKGROUND", (col, 0), (col, 0), CARD),
            ("BOX", (col, 0), (col, 0), 0.6, HAIRLINE),
            ("LEFTPADDING", (col, 0), (col, 0), 10),
            ("RIGHTPADDING", (col, 0), (col, 0), 10),
        ]
        col += 1
        if i != n - 1:
            row.append("")
            widths.append(gutter)
            style_cmds += [
                ("LEFTPADDING", (col, 0), (col, 0), 0),
                ("RIGHTPADDING", (col, 0), (col, 0), 0),
            ]
            col += 1
    t = Table([row], colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle(style_cmds))
    return t


def styled_table(tbl, styles, qa):
    cols = tbl.get("columns") or []
    rows = tbl.get("rows") or []
    if not cols:
        return None
    ncols = len(cols)
    rows = [r for r in rows if isinstance(r, (list, tuple))]

    # numeric-column auto-detect
    numeric = []
    for i in range(ncols):
        vals = [r[i] for r in rows if i < len(r) and str(r[i]).strip() != ""]
        numeric.append(bool(vals) and all(_is_num(v) for v in vals))

    cap = 28
    shown = rows[:cap]
    hidden = len(rows) - len(shown)

    # header
    head = []
    for i, c in enumerate(cols):
        st = styles["cell_head_r"] if numeric[i] else styles["cell_head"]
        head.append(Paragraph(_esc(c), st))
    data = [head]
    for r in shown:
        cells = []
        for i in range(ncols):
            raw = r[i] if i < len(r) else ""
            st = styles["cell_r"] if numeric[i] else styles["cell"]
            cells.append(Paragraph(_esc(_fmt_cell(raw)), st))
        data.append(cells)

    # proportional column widths from content length
    maxlen = []
    for i in range(ncols):
        ml = len(str(cols[i]))
        for r in shown:
            if i < len(r):
                ml = max(ml, len(_fmt_cell(r[i])))
        maxlen.append(max(ml, 3))
    tot = sum(maxlen) or 1
    widths = [max(CONTENT_W * 0.07, min(CONTENT_W * 0.42, CONTENT_W * m / tot))
              for m in maxlen]
    scale = CONTENT_W / sum(widths)
    widths = [w * scale for w in widths]

    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, HAIRLINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, CARD]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
    ]
    t.setStyle(TableStyle(ts))
    qa["tables"] += 1
    out = [t]
    if hidden > 0:
        out.append(Paragraph(f"+{hidden} more row{'s' if hidden != 1 else ''} "
                             f"not shown", styles["table_note"]))
    return out


def takeaway_callout(text, styles):
    inner = [
        Paragraph("TAKEAWAY", styles["take_label"]),
        Paragraph(_esc(text), styles["take_body"]),
    ]
    t = Table([["", inner]], colWidths=[3, CONTENT_W - 3], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), ACCENT),
        ("BACKGROUND", (1, 0), (1, 0), CARD),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 0),
        ("LEFTPADDING", (1, 0), (1, 0), 12),
        ("RIGHTPADDING", (1, 0), (1, 0), 12),
        ("TOPPADDING", (1, 0), (1, 0), 9),
        ("BOTTOMPADDING", (1, 0), (1, 0), 10),
    ]))
    return t


def rec_markup(text):
    """Bold the lead sentence, normal remainder."""
    t = str(text).strip()
    m = re.match(r"(.+?[.:!?])(\s+)(.+)", t, re.S)
    if m and len(m.group(1)) <= 160:
        return f"<b>{_esc(m.group(1))}</b> {_esc(m.group(3))}"
    return f"<b>{_esc(t)}</b>"


# ---- assembly ---------------------------------------------------------------
def image_flowable(buf, aspect, max_w=6.4 * inch):
    max_w = min(max_w, CONTENT_W)
    return Image(buf, width=max_w, height=max_w * aspect)


def main():
    spec = load_spec()
    _apply_theme(spec)
    styles = build_styles()
    qa = {"charts_ok": 0, "charts_failed": 0, "tables": 0, "sections": 0,
          "placeholders": 0}

    # placeholder scan across all text (exclude the "theme" styling object —
    # it carries hex config, not prose, and its trailing braces are not content)
    try:
        scan_spec = ({k: v for k, v in spec.items() if k != "theme"}
                     if isinstance(spec, dict) else spec)
        blob = json.dumps(scan_spec, default=str)
        qa["placeholders"] = len(_PLACEHOLDER_RE.findall(blob))
    except Exception:
        qa["placeholders"] = 0

    story = []
    try:
        story += cover_flowables(spec, styles)
    except Exception:
        story = [Paragraph(_esc(spec.get("title") or "Report"), styles["cover_title"]),
                 PageBreak()]

    content = []  # everything after the cover
    try:
        if spec.get("exec_summary"):
            content.append(h1_block("Executive Summary", styles,
                           extra=[Paragraph(_esc(spec["exec_summary"]), styles["body"])]))

        kpis = spec.get("kpis")
        if isinstance(kpis, list) and any(isinstance(k, dict) for k in kpis):
            band = kpi_band(kpis, styles)
            if band is not None:
                content.append(h1_block("Key Metrics", styles,
                               extra=[band, Spacer(1, 0.12 * inch)]))

        for sec in (spec.get("sections") or []):
            if not isinstance(sec, dict):
                continue
            qa["sections"] += 1
            block = []
            heading = sec.get("heading")
            body = sec.get("body")
            first = [Paragraph(_esc(body), styles["body"])] if body else []
            if heading:
                content.append(h1_block(heading, styles, extra=first))
            elif first:
                content.extend(first)

            chart = sec.get("chart")
            if isinstance(chart, dict):
                res = render_chart(chart, qa)
                if res is not None:
                    buf, aspect = res
                    block.append(Spacer(1, 0.05 * inch))
                    block.append(image_flowable(buf, aspect))
                    block.append(Spacer(1, 0.12 * inch))

            tbl = sec.get("table")
            if isinstance(tbl, dict):
                built = styled_table(tbl, styles, qa)
                if built:
                    block.append(Spacer(1, 0.04 * inch))
                    block.extend(built)

            take = sec.get("takeaway")
            if take:
                block.append(Spacer(1, 0.14 * inch))
                block.append(takeaway_callout(take, styles))

            if block:
                content.extend(block)
            content.append(Spacer(1, 0.22 * inch))

        recs = spec.get("recommendations")
        if isinstance(recs, list) and recs:
            items = [ListItem(Paragraph(rec_markup(r), styles["rec"]),
                              value=i + 1, leftIndent=6)
                     for i, r in enumerate(recs) if r is not None and str(r).strip()]
            if items:
                lst = ListFlowable(items, bulletType="1", bulletFormat="%s.",
                                   bulletColor=ACCENT, bulletFontName="Helvetica-Bold",
                                   leftIndent=18, bulletFontSize=9.8)
                content.append(h1_block("Recommendations", styles, extra=[lst]))
    except Exception as exc:
        content.append(Paragraph(
            "Some content could not be rendered: " + _esc(exc), styles["body"]))

    if not content:
        content.append(Paragraph("No content was provided for this report.",
                                 styles["body"]))
    story += content

    # ---- document with cover + content page templates ----
    doc = BaseDocTemplate(
        "report.pdf", pagesize=letter,
        leftMargin=MARGIN_X, rightMargin=MARGIN_X,
        topMargin=MARGIN_TB, bottomMargin=MARGIN_TB,
        title=str(spec.get("title") or "Report"), author=BRAND_LINE)
    doc._header_title = str(spec.get("title") or "Report")[:90]
    frame = Frame(MARGIN_X, MARGIN_TB, CONTENT_W, PAGE_H - 2 * MARGIN_TB,
                  id="body", leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    cover_frame = Frame(MARGIN_X, MARGIN_TB, CONTENT_W, PAGE_H - 2 * MARGIN_TB,
                        id="cover", leftPadding=0, rightPadding=0,
                        topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=_cover_canvas),
        PageTemplate(id="content", frames=[frame], onPage=_content_canvas),
    ])

    # after the cover's PageBreak, switch to the content template
    from reportlab.platypus.doctemplate import NextPageTemplate
    story2 = [NextPageTemplate("content")] + story

    try:
        doc.build(story2)
    except Exception as exc:
        # last-resort fallback: minimal but valid PDF, never raise
        try:
            from reportlab.platypus import SimpleDocTemplate
            SimpleDocTemplate("report.pdf", pagesize=letter).build(
                [Paragraph(_esc(spec.get("title") or "Report"), styles["h1"]),
                 Paragraph("This report could not be fully rendered: "
                           f"{_esc(exc)}", styles["body"])])
        except Exception:
            with open("report.pdf", "wb") as fh:
                fh.write(b"%PDF-1.4\n%%EOF\n")

    pages = getattr(doc, "page", "?")
    print("WROTE report.pdf")
    for w in THEME_WARNINGS:
        print("QA WARNING: %s" % w)
    print(f"QA: pages={pages} sections={qa['sections']} "
          f"charts={qa['charts_ok']}ok/{qa['charts_failed']}fail "
          f"tables={qa['tables']} placeholders={qa['placeholders']} "
          f"theme={THEME_LABEL}")


if __name__ == "__main__":
    main()
