"""Deck visual QA — deterministic layout linter for a produced .pptx.

Phase 2 of the deck-pro plan. Instead of rendering + a vision-model round-trip
(slow, costs tokens, non-deterministic), this inspects the .pptx geometry
directly with python-pptx and flags the exact defects that make a deck look
amateur — the same ones the improvised slides path produced:

  * off_edge   — a shape extends beyond the slide canvas
  * overlap    — two TEXT boxes overlap enough to collide visually
  * empty      — a slide has no visible content
  * overflow   — a text box holds far more text than its box can show

Returns {ok: bool, issues: [{slide, type, detail}], summary: str}. Pure +
fail-soft: any parse error returns ok=True with no issues (never blocks the
download of a deck that already built).
"""

from __future__ import annotations

import io
import logging
from typing import Any, Dict, List, Tuple

logger = logging.getLogger(__name__)

# A text box is "overflowing" when its characters need more area than the box
# provides, using the same conservative glyph metric as the builder. Tuned to
# only fire on genuine overflow, not near-full boxes.
_GLYPH_RATIO = 0.52          # avg advance ≈ ratio·pt
_LINE_SPACING = 1.2
_OVERLAP_MIN_FRAC = 0.25     # min overlap area (fraction of smaller box) to flag
_EMU_PER_IN = 914400


def _rect(shape) -> Tuple[float, float, float, float]:
    """Shape bbox in inches (left, top, right, bottom); None-safe."""
    left = (shape.left or 0) / _EMU_PER_IN
    top = (shape.top or 0) / _EMU_PER_IN
    w = (shape.width or 0) / _EMU_PER_IN
    h = (shape.height or 0) / _EMU_PER_IN
    return left, top, left + w, top + h


def _intersect_area(a, b) -> float:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    return ix * iy


def _area(r) -> float:
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def _text_len(shape) -> int:
    try:
        if shape.has_text_frame:
            return len((shape.text or "").strip())
    except Exception:
        pass
    return 0


def _estimated_capacity(shape) -> int:
    """Rough character capacity of a text box at its first run's font size."""
    try:
        w_in = (shape.width or 0) / _EMU_PER_IN
        h_in = (shape.height or 0) / _EMU_PER_IN
        pt = 18.0
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                if r.font and r.font.size:
                    pt = r.font.size.pt
                    raise StopIteration
    except StopIteration:
        pass
    except Exception:
        return 10_000
    char_w = max(1.0, pt * _GLYPH_RATIO)
    line_h = pt * _LINE_SPACING
    chars_per_line = max(1, int((w_in * 72.0) / char_w))
    lines = max(1, int((h_in * 72.0) / line_h))
    return chars_per_line * lines


def check_deck_bytes(pptx_bytes: bytes) -> Dict[str, Any]:
    """Lint a .pptx given its raw bytes. Never raises."""
    try:
        from pptx import Presentation
    except Exception as e:  # python-pptx missing — skip QA
        logger.warning("deck_visual_qa: python-pptx unavailable: %s", e)
        return {"ok": True, "issues": [], "summary": "QA skipped (no python-pptx)."}

    try:
        prs = Presentation(io.BytesIO(pptx_bytes))
    except Exception as e:
        logger.warning("deck_visual_qa: could not open pptx: %s", e)
        return {"ok": True, "issues": [], "summary": "QA skipped (unreadable pptx)."}

    sw = (prs.slide_width or 0) / _EMU_PER_IN
    sh = (prs.slide_height or 0) / _EMU_PER_IN
    tol = 0.08  # inch tolerance for off-edge (rounding / stroke width)
    issues: List[Dict[str, Any]] = []

    for si, slide in enumerate(prs.slides, start=1):
        text_boxes: List[Tuple[Any, Tuple[float, float, float, float]]] = []
        visible = 0
        for shape in slide.shapes:
            try:
                r = _rect(shape)
            except Exception:
                continue
            if _area(r) > 0:
                visible += 1
            # off-edge
            if sw and sh and (
                r[0] < -tol or r[1] < -tol or r[2] > sw + tol or r[3] > sh + tol
            ):
                issues.append({
                    "slide": si, "type": "off_edge",
                    "detail": f"a shape extends past the slide edge "
                              f"(bbox {r[0]:.1f},{r[1]:.1f}→{r[2]:.1f},{r[3]:.1f} "
                              f"vs {sw:.1f}x{sh:.1f})",
                })
            # collect meaningful text boxes for overlap check
            if _text_len(shape) >= 2:
                text_boxes.append((shape, r))
                cap = _estimated_capacity(shape)
                if cap and _text_len(shape) > cap * 1.6:
                    issues.append({
                        "slide": si, "type": "overflow",
                        "detail": f"text box holds ~{_text_len(shape)} chars but "
                                  f"only ~{cap} fit — will clip or overrun.",
                    })
        # overlap between text boxes
        for i in range(len(text_boxes)):
            for j in range(i + 1, len(text_boxes)):
                ra, rb = text_boxes[i][1], text_boxes[j][1]
                inter = _intersect_area(ra, rb)
                if inter <= 0:
                    continue
                smaller = min(_area(ra), _area(rb)) or 1.0
                if inter / smaller >= _OVERLAP_MIN_FRAC:
                    issues.append({
                        "slide": si, "type": "overlap",
                        "detail": f"two text boxes overlap "
                                  f"(~{int(100 * inter / smaller)}% of the smaller) "
                                  f"— likely colliding text.",
                    })
        if visible == 0:
            issues.append({"slide": si, "type": "empty",
                           "detail": "slide has no visible content."})

    ok = len(issues) == 0
    if ok:
        summary = f"Visual QA passed: {len(prs.slides)} slide(s), no layout defects."
    else:
        kinds = sorted({i["type"] for i in issues})
        summary = (f"Visual QA found {len(issues)} issue(s) "
                   f"({', '.join(kinds)}) across the deck.")
    return {"ok": ok, "issues": issues, "summary": summary}
