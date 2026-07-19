"""Doc-drop: drop any document → automatic analysis + insights (HYBRID_DOC_DROP).

P3 of the cloud-OpenCode plan. The north star is "push any document in chat and
get analysis and insights" like Cowork / GPT-Work. This module turns ONE uploaded
file into a structured brief in a single cheap LLM pass, and (optionally) writes
that brief into a report so it renders in the conversation without the user having
to phrase a question.

Two document classes, both fail-soft:
  * Tabular  (.csv / .xlsx / .xls) → a lightweight local profile (shape, columns +
    dtypes, null %, sample rows, numeric summary) → the model reads the profile and
    returns what the data is + notable patterns + suggested analyses.
  * Unstructured (.pdf / .docx / .pptx / .txt / .md / .html / .json …) → text via
    the existing `file_ingest._extract_text` → the model summarises + pulls key
    points + entities + suggested actions.

Reuses: `file_ingest._resolve_upload_path` / `_extract_text` (extraction), the org
default model via `LLMService.get_default_model`, and `LLM(...).inference` (the same
OpenRouter one-shot path as follow-ups). NO new engine, NO credentials touched.

Flag OFF → callers no-op. Never raises out of `analyze_document`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_MAX_TEXT_CHARS = 12000     # cap unstructured text handed to the model
_SAMPLE_ROWS = 8
_MAX_COLS = 60

_TABULAR_EXTS = {".csv", ".tsv", ".xlsx", ".xlsm", ".xls"}


def _is_tabular(filename: str) -> bool:
    return os.path.splitext(filename or "")[1].lower() in _TABULAR_EXTS


def _load_frame(path: str, filename: str):
    """Load a tabular file into a DataFrame (first sheet for Excel). None on failure."""
    ext = os.path.splitext(filename or path or "")[1].lower()
    try:
        import pandas as pd
        if ext in (".csv", ".tsv"):
            sep = "\t" if ext == ".tsv" else ","
            return pd.read_csv(path, sep=sep, nrows=50000)
        return pd.read_excel(path, sheet_name=0, nrows=50000)
    except Exception:  # noqa: BLE001
        logger.warning("doc_drop: frame load failed for %s", filename, exc_info=True)
        return None


def _profile_frame(df) -> Dict[str, Any]:
    """Compact, JSON-safe profile of a DataFrame for the model + the caller."""
    try:
        cols = list(df.columns)[:_MAX_COLS]
        n = int(len(df))
        columns: List[Dict[str, Any]] = []
        for c in cols:
            s = df[c]
            null_pct = round(float(s.isna().mean()) * 100.0, 1) if n else 0.0
            col: Dict[str, Any] = {
                "name": str(c),
                "dtype": str(s.dtype),
                "null_pct": null_pct,
                "distinct": int(s.nunique(dropna=True)),
            }
            try:
                import pandas as pd
                if pd.api.types.is_numeric_dtype(s):
                    d = s.dropna()
                    if len(d):
                        col["min"] = float(d.min())
                        col["max"] = float(d.max())
                        col["mean"] = round(float(d.mean()), 3)
                else:
                    top = s.dropna().astype(str).value_counts().head(5)
                    col["top_values"] = [str(k) for k in top.index.tolist()]
            except Exception:  # noqa: BLE001
                pass
            columns.append(col)
        sample = []
        try:
            for _, row in df.head(_SAMPLE_ROWS).iterrows():
                sample.append({str(k): (None if _isna(v) else _jsonable(v))
                               for k, v in row.items() if str(k) in {c["name"] for c in columns}})
        except Exception:  # noqa: BLE001
            sample = []
        return {"rows": n, "col_count": int(df.shape[1]), "columns": columns, "sample": sample}
    except Exception:  # noqa: BLE001
        return {"rows": 0, "col_count": 0, "columns": [], "sample": []}


def _isna(v) -> bool:
    try:
        import pandas as pd
        return bool(pd.isna(v))
    except Exception:  # noqa: BLE001
        return v is None


def _jsonable(v):
    try:
        import numpy as np
        if isinstance(v, (np.integer,)):
            return int(v)
        if isinstance(v, (np.floating,)):
            return float(v)
    except Exception:  # noqa: BLE001
        pass
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    return str(v)


_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def _parse_brief(raw: str) -> Optional[Dict[str, Any]]:
    """Pull the JSON brief out of the model's reply. None if unparseable."""
    if not raw:
        return None
    m = _JSON_RE.search(raw)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0), strict=False)
        return obj if isinstance(obj, dict) else None
    except Exception:  # noqa: BLE001
        return None


def _build_prompt(*, filename: str, kind: str, profile: Optional[Dict[str, Any]],
                  text: str) -> str:
    parts = [
        "You are a senior analyst. A user dropped a document into the chat and wants "
        "an immediate, useful read of it — what it is, the key facts/insights, and what "
        "to do next. Be concrete and cite real values; never invent numbers.",
        "",
        f'Document: "{filename}" (kind: {kind})',
        "",
    ]
    if profile is not None:
        parts += [
            "DATA PROFILE (computed locally — trust it):",
            json.dumps(profile, ensure_ascii=False)[:8000],
            "",
        ]
    if text:
        parts += ["DOCUMENT TEXT (excerpt):", text[:_MAX_TEXT_CHARS], ""]
    parts += [
        "Return ONLY a single JSON object (no prose, no markdown fences) with EXACTLY "
        "these keys:",
        '{',
        '  "title": "<short human title for this document>",',
        '  "kind": "<data table | report | contract | spec | notes | other>",',
        '  "summary": "<2-3 sentence plain-language summary>",',
        '  "key_points": ["<3-6 concrete findings, each citing a real value/column/section>"],',
        '  "suggested_actions": ["<2-4 things the user could do next with this>"],',
        '  "suggested_questions": ["<3 questions the user might ask about it>"]',
        '}',
    ]
    return "\n".join(parts)


def _render_markdown(brief: Dict[str, Any], *, filename: str) -> str:
    """Render the brief as chat markdown for a completion block."""
    def _lines(items):
        return "\n".join(f"- {str(x)}" for x in (items or []) if str(x).strip())
    title = brief.get("title") or filename
    out = [f"**{title}**", "", (brief.get("summary") or "").strip(), ""]
    kp = _lines(brief.get("key_points"))
    if kp:
        out += ["**Key insights**", kp, ""]
    sa = _lines(brief.get("suggested_actions"))
    if sa:
        out += ["**Suggested next steps**", sa, ""]
    sq = _lines(brief.get("suggested_questions"))
    if sq:
        out += ["**You could ask**", sq, ""]
    return "\n".join(out).strip()


async def _write_chat(db, *, organization, user, report_id: str, filename: str,
                      prompt_text: str, markdown: str, model: Any) -> None:
    """Bridge the brief into a report as a user→system completion so it renders in
    the conversation. Fail-soft — a bridge failure never fails the analysis."""
    try:
        from app.models.completion import Completion
        from app.models.completion_block import CompletionBlock
        model_name = getattr(model, "model_id", None) or getattr(model, "name", None) or ""
        uc = Completion(prompt={"content": prompt_text}, completion=None,
                        model=model_name, report_id=report_id, turn_index=0,
                        message_type="text", role="user", status="success",
                        user_id=str(user.id))
        db.add(uc); await db.commit(); await db.refresh(uc)
        sc = Completion(prompt=None, completion={"content": markdown[:8000]},
                        model=model_name, report_id=report_id, parent_id=uc.id,
                        turn_index=1, message_type="ai_completion",
                        role="system", status="success")
        db.add(sc); await db.commit(); await db.refresh(sc)
        db.add(CompletionBlock(completion_id=sc.id, source_type="final",
                               block_index=0, title="Document analysis",
                               content=markdown[:8000], status="completed"))
        await db.commit()
    except Exception:  # noqa: BLE001
        logger.exception("doc_drop: chat bridge failed for report %s", report_id)


async def analyze_document(db, *, organization, user, file, model: Any = None,
                           report_id: Optional[str] = None) -> Dict[str, Any]:
    """Analyze one uploaded file → {ok, brief, ...}. Never raises.

    `file` is a File ORM row (or anything with .filename / .path). When `report_id`
    is given, the brief is also written into that report as a chat turn."""
    try:
        from app.settings.hybrid_flags import flags
        if not flags.DOC_DROP:
            return {"ok": False, "error": "doc drop disabled"}
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": "doc drop disabled"}

    fname = getattr(file, "filename", "") or ""
    from app.services.knowledge.file_ingest import _resolve_upload_path, _extract_text
    abs_path = _resolve_upload_path(getattr(file, "path", "") or "")
    if not abs_path:
        return {"ok": False, "error": "file not found on disk"}

    tabular = _is_tabular(fname)
    profile: Optional[Dict[str, Any]] = None
    text = ""
    if tabular:
        df = await asyncio.to_thread(_load_frame, abs_path, fname)
        if df is None:
            return {"ok": False, "error": "could not read table"}
        profile = await asyncio.to_thread(_profile_frame, df)
        kind = "data table"
    else:
        text = (await asyncio.to_thread(_extract_text, abs_path, fname) or "").strip()
        if not text:
            return {"ok": False, "error": "nothing extractable from document"}
        kind = "document"

    # Resolve the org small default model once.
    if model is None:
        try:
            from app.services.llm_service import LLMService
            model = await LLMService().get_default_model(db, organization, user, is_small=True)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"no model: {e}"}
    if model is None:
        return {"ok": False, "error": "no default model"}

    prompt = _build_prompt(filename=fname, kind=kind, profile=profile, text=text)

    def _infer() -> str:
        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker
        return LLM(model, usage_session_maker=async_session_maker).inference(
            prompt, usage_scope="doc_drop")

    try:
        raw = await asyncio.to_thread(_infer)
    except Exception as e:  # noqa: BLE001
        logger.warning("doc_drop: inference failed for %s: %s", fname, e)
        return {"ok": False, "error": "analysis failed"}

    brief = _parse_brief(raw) or {}
    # Guarantee the shape even if the model drifted.
    brief.setdefault("title", fname)
    brief.setdefault("kind", kind)
    brief.setdefault("summary", (raw or "").strip()[:400])
    for k in ("key_points", "suggested_actions", "suggested_questions"):
        if not isinstance(brief.get(k), list):
            brief[k] = []
    if profile is not None:
        brief["data_profile"] = {"rows": profile.get("rows"),
                                 "col_count": profile.get("col_count"),
                                 "columns": [c["name"] for c in profile.get("columns", [])]}

    markdown = _render_markdown(brief, filename=fname)
    if report_id:
        await _write_chat(db, organization=organization, user=user, report_id=report_id,
                          filename=fname, prompt_text=f"Analyze the document {fname}.",
                          markdown=markdown, model=model)

    return {"ok": True, "brief": brief, "markdown": markdown,
            "kind": kind, "filename": fname, "wrote_chat": bool(report_id)}
