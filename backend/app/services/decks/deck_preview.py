"""Server-side document preview — render a produced file to cached PNGs so the
UI can VIEW it (esp. .pptx decks) without PowerPoint.

For .pptx/.ppt  → LibreOffice converts to PDF, then each PDF page is rasterized
                  to a PNG (~1280px wide) and cached under uploads/previews/<file_id>/<n>.png.
For .pdf        → each page rasterized the same way.
For .xlsx/.xls  → NO image render; the sheet count is returned and the sheet
                  data is served separately as JSON (see the /preview/sheet route).
Anything else   → {"kind": "none", "count": 0}.

Idempotent + cached (skips re-render if <file_id>/1.png already exists) and
fail-soft: any render error returns {"kind": "none", "count": 0} and logs a
warning — it NEVER raises into the request.
"""

from __future__ import annotations

import glob
import logging
import os
import subprocess
import tempfile
import uuid

logger = logging.getLogger(__name__)

_MAX_PAGES = 60
_TARGET_WIDTH = 1280           # px, long-edge target for rasterized pages
_LO_TIMEOUT = 60               # seconds, bound on the libreoffice subprocess

_PPTX_EXTS = (".pptx", ".ppt")
_PDF_EXTS = (".pdf",)
_XLSX_EXTS = (".xlsx", ".xls")
_DOC_EXTS = (".docx", ".doc")


def _abs_path(file_row) -> str:
    """Resolve the file's absolute path. Worker cwd is /app/backend and File.path
    is stored relative to it (e.g. uploads/files/<uuid>_<name>.pptx); also
    tolerate an already-absolute path."""
    p = file_row.path or ""
    if os.path.isabs(p):
        return p
    return os.path.join(os.getcwd(), p)


def _previews_dir(file_id: str) -> str:
    return os.path.join(os.getcwd(), "uploads", "previews", str(file_id))


def _count_cached(pdir: str) -> int:
    """Count contiguous 1-based <n>.png files already on disk."""
    n = 0
    while os.path.exists(os.path.join(pdir, f"{n + 1}.png")):
        n += 1
    return n


def preview_png_path(file_id: str, n: int) -> str:
    """Absolute path of the nth (1-based) cached PNG. May not exist."""
    return os.path.join(_previews_dir(file_id), f"{n}.png")


def _rasterize_pdf(pdf_path: str, pdir: str) -> int:
    """Rasterize each PDF page → <pdir>/<n>.png (1-based, ~1280px wide). Returns
    the page count written. Uses PyMuPDF (fitz)."""
    import fitz  # PyMuPDF

    os.makedirs(pdir, exist_ok=True)
    written = 0
    doc = fitz.open(pdf_path)
    try:
        for i, page in enumerate(doc):
            if i >= _MAX_PAGES:
                break
            width = page.rect.width or 1.0
            zoom = _TARGET_WIDTH / width
            # clamp zoom so tiny pages don't explode and huge ones stay legible
            zoom = max(0.5, min(zoom, 4.0))
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(os.path.join(pdir, f"{i + 1}.png"))
            written += 1
    finally:
        doc.close()
    return written


def _pptx_to_pdf(src_abs: str, out_dir: str) -> str:
    """Convert a .pptx/.ppt to PDF via headless LibreOffice. Returns the PDF path.
    Uses an isolated per-call UserInstallation profile to avoid profile-lock
    collisions under concurrency."""
    profile = os.path.join(tempfile.gettempdir(), f"lo_{uuid.uuid4().hex}")
    cmd = [
        "libreoffice",
        "--headless",
        f"-env:UserInstallation=file://{profile}",
        "--convert-to",
        "pdf",
        "--outdir",
        out_dir,
        src_abs,
    ]
    subprocess.run(
        cmd,
        check=True,
        timeout=_LO_TIMEOUT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    base = os.path.splitext(os.path.basename(src_abs))[0]
    pdf_path = os.path.join(out_dir, base + ".pdf")
    if not os.path.exists(pdf_path):
        # LibreOffice occasionally names by a sanitized base — fall back to any pdf.
        pdfs = glob.glob(os.path.join(out_dir, "*.pdf"))
        if not pdfs:
            raise FileNotFoundError("libreoffice produced no PDF")
        pdf_path = pdfs[0]
    return pdf_path


def _render_via_libreoffice(file_id: str, src_abs: str) -> int:
    """Convert any LibreOffice-openable doc (pptx/docx/xlsx) → PDF → cached PNG
    pages under previews/<file_id>/. Returns page count written (0 on failure).
    Uses the cache: skips re-render if pages already exist. Never raises."""
    try:
        if not os.path.exists(src_abs):
            return 0
        pdir = _previews_dir(file_id)
        cached = _count_cached(pdir)
        if cached > 0:
            return cached
        with tempfile.TemporaryDirectory(prefix="deckprev_") as tmp:
            pdf_path = _pptx_to_pdf(src_abs, tmp)  # generic: any LO input → PDF
            return _rasterize_pdf(pdf_path, pdir)
    except Exception as e:  # noqa: BLE001
        logger.warning("deck_preview: libreoffice render failed for %s: %s", file_id, e)
        return 0


def _sheet_count(src_abs: str) -> int:
    import openpyxl

    wb = openpyxl.load_workbook(src_abs, read_only=True, data_only=True)
    try:
        return len(wb.sheetnames)
    finally:
        wb.close()


def ensure_previews(file_row) -> dict:
    """Given a File ORM row, ensure cached previews exist and return meta:
      {"kind": "slides"|"pdf"|"sheet"|"none", "count": N}

    Idempotent + cached + fail-soft (never raises)."""
    try:
        file_id = str(file_row.id)
        src_abs = _abs_path(file_row)
        ext = os.path.splitext(src_abs)[1].lower()

        # Excel: render a FAITHFUL page image (shows charts + formatting) via
        # LibreOffice. Fall back to the interactive sheet-table view only if the
        # image render fails — so a workbook always previews with something useful.
        if ext in _XLSX_EXTS:
            count = _render_via_libreoffice(file_id, src_abs)
            if count > 0:
                return {"kind": "sheet_img", "count": count}
            try:
                return {"kind": "sheet", "count": _sheet_count(src_abs)}
            except Exception as e:  # noqa: BLE001
                logger.warning("deck_preview: sheet count failed for %s: %s", file_id, e)
                return {"kind": "none", "count": 0}

        # Word: render page images via LibreOffice (was unsupported → "no preview").
        if ext in _DOC_EXTS:
            count = _render_via_libreoffice(file_id, src_abs)
            return {"kind": "doc", "count": count} if count > 0 else {"kind": "none", "count": 0}

        if ext in _PPTX_EXTS:
            kind = "slides"
        elif ext in _PDF_EXTS:
            kind = "pdf"
        else:
            return {"kind": "none", "count": 0}

        if not os.path.exists(src_abs):
            logger.warning("deck_preview: source missing %s", src_abs)
            return {"kind": "none", "count": 0}

        pdir = _previews_dir(file_id)
        cached = _count_cached(pdir)
        if cached > 0:
            return {"kind": kind, "count": cached}

        # Render.
        if kind == "pdf":
            count = _rasterize_pdf(src_abs, pdir)
        else:
            with tempfile.TemporaryDirectory(prefix="deckprev_") as tmp:
                pdf_path = _pptx_to_pdf(src_abs, tmp)
                count = _rasterize_pdf(pdf_path, pdir)

        if count <= 0:
            return {"kind": "none", "count": 0}
        return {"kind": kind, "count": count}
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "deck_preview: render failed for %s: %s",
            getattr(file_row, "id", "?"),
            e,
        )
        return {"kind": "none", "count": 0}


def read_sheet_preview(file_row, *, max_rows: int = 200, max_cols: int = 40, max_sheets: int = 5) -> dict:
    """For xlsx/xls only: return {"sheets":[{name,columns,rows}]} (cap rows×cols,
    first N sheets). Non-xlsx (or any error) → {"sheets": []}. Never raises."""
    try:
        src_abs = _abs_path(file_row)
        ext = os.path.splitext(src_abs)[1].lower()
        if ext not in _XLSX_EXTS or not os.path.exists(src_abs):
            return {"sheets": []}

        import openpyxl

        wb = openpyxl.load_workbook(src_abs, read_only=True, data_only=True)
        sheets = []
        try:
            for name in wb.sheetnames[:max_sheets]:
                ws = wb[name]
                columns: list = []
                rows: list = []
                for r_idx, row in enumerate(ws.iter_rows(values_only=True)):
                    cells = ["" if v is None else str(v) for v in row[:max_cols]]
                    if r_idx == 0:
                        columns = cells
                        continue
                    rows.append(cells)
                    if len(rows) >= max_rows:
                        break
                sheets.append({"name": name, "columns": columns, "rows": rows})
        finally:
            wb.close()
        return {"sheets": sheets}
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "deck_preview: sheet preview failed for %s: %s",
            getattr(file_row, "id", "?"),
            e,
        )
        return {"sheets": []}
