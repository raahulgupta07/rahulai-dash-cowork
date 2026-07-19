"""Rolling context compaction (upstream bagofwords #689, native port).

Long conversations eventually push the rendered message history toward the
model's context ceiling. This module folds the OLDER portion of a report's
turns into a single dense "rolling summary" (carrying the previous summary
forward so it's truly rolling), persists it on the report, and lets the message
builder render that summary in place of the folded turns while the most recent
turns stay raw.

Gated on ``flags.ROLLING_COMPACT`` (env ``HYBRID_ROLLING_COMPACT``, default
OFF). Everything here is FAIL-SOFT: any error → return ``None`` and the caller
proceeds with the full, uncompacted window exactly as today. OFF is
byte-identical.

Public surface
--------------
    def get_rolling_summary(report) -> dict | None
    def estimate_conversation_tokens(text: str) -> int
    async def maybe_compact(db, report, model, *, organization=None, user=None) -> dict | None

Persistence (NO migration): the rolling summary lives in the report's generic
``config`` JSON bag under the ``rolling_summary`` key::

    report.config["rolling_summary"] = {
        "text": str,                 # the dense rolling summary
        "upto_completion_id": str,   # last folded completion (boundary)
        "upto_created_at": str,      # boundary.created_at ISO (fold comparator)
        "created_at": str,           # when this summary was written (ISO)
    }

The message builder reads this via ``get_rolling_summary`` and folds every loaded
completion at-or-before ``upto_created_at`` into the summary line.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select

from app.settings.logging_config import get_logger

logger = get_logger(__name__)

# Compact once the rendered history estimate crosses this fraction of the
# model's context window. Mirrors the static-compaction default ratio.
_RATIO = 0.75

# Keep at least this many of the newest completions raw (≈ the last ~6 turns,
# a turn being a user+system pair). Only turns OLDER than this are ever folded.
_MIN_RECENT_COMPLETIONS = 12

# Per-turn caps for the summarization prompt (keep the LLM call cheap).
_MAX_TURN_CHARS = 1400
_MAX_PREV_SUMMARY_CHARS = 4000
_MAX_FOLD_CHARS = 12000
# Hard cap on the PERSISTED rolling summary so it stays bounded across successive
# compactions (each fold feeds the previous summary back in as input).
_MAX_SUMMARY_CHARS = 6000


def _content(obj: Any) -> str:
    """Pull a 'content' string from a JSON column (dict | str | other)."""
    try:
        if isinstance(obj, dict):
            return str(obj.get("content") or obj.get("message") or "")
        if isinstance(obj, str):
            return obj
    except Exception:
        pass
    return ""


def get_rolling_summary(report) -> Optional[Dict[str, Any]]:
    """Return the persisted rolling-summary dict for a report, or ``None``.

    Reads ``report.config['rolling_summary']``. Never raises.
    """
    try:
        cfg = getattr(report, "config", None) or {}
        rs = cfg.get("rolling_summary") if isinstance(cfg, dict) else None
        if isinstance(rs, dict) and rs.get("text"):
            return rs
    except Exception:
        pass
    return None


def estimate_conversation_tokens(text: str) -> int:
    """Cheap chars/4 token estimate over rendered history text. Never raises."""
    try:
        return max(0, (len(text or "") + 3) // 4)
    except Exception:
        return 0


async def _load_completions_after(
    db, report_id: str, after_iso: Optional[str]
) -> List[Any]:
    """Load this report's completions in chronological order, optionally only
    those strictly newer than a boundary ``created_at`` (ISO). Fail-soft → []."""
    from app.models.completion import Completion

    try:
        rows = (
            await db.execute(
                select(Completion)
                .where(Completion.report_id == report_id)
                .order_by(Completion.created_at.asc(), Completion.turn_index.asc())
            )
        ).scalars().all()
    except Exception:
        return []

    if not after_iso:
        return list(rows)

    boundary = _parse_iso(after_iso)
    if boundary is None:
        return list(rows)
    out: List[Any] = []
    for c in rows:
        cc = getattr(c, "created_at", None)
        if cc is not None and cc <= boundary:
            continue
        out.append(c)
    return out


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value) if value else None
    except Exception:
        return None


def _render_turn(completion) -> str:
    """Render one completion to a line. Full-length so the token ESTIMATE isn't
    under-counted; the fold text truncates separately when prompting the LLM."""
    role = getattr(completion, "role", None)
    if role == "user":
        text = _content(getattr(completion, "prompt", None)).strip()
        return f"User: {text}" if text else ""
    text = _content(getattr(completion, "completion", None)).strip()
    return f"Assistant: {text}" if text else ""


def _render_turns(completions: List[Any]) -> List[Tuple[Any, str]]:
    out: List[Tuple[Any, str]] = []
    for c in completions:
        line = _render_turn(c)
        if line:
            out.append((c, line))
    return out


def _cap_turn(line: str) -> str:
    """Truncate a rendered turn line for the (cheap) summarization prompt."""
    return line[:_MAX_TURN_CHARS] if len(line) > _MAX_TURN_CHARS else line


def _build_prompt(prev_summary: str, fold_text: str) -> str:
    prev_block = (
        f"PREVIOUS ROLLING SUMMARY (already covers even older turns — carry it "
        f"forward, do not drop its facts):\n{prev_summary[:_MAX_PREV_SUMMARY_CHARS]}\n\n"
        if prev_summary
        else ""
    )
    return (
        "You are maintaining a ROLLING SUMMARY of an ongoing data-analytics "
        "conversation so the older turns can be dropped from the model's context "
        "without losing what matters.\n\n"
        f"{prev_block}"
        "NEWER TURNS TO FOLD IN (user questions and assistant answers):\n"
        f"{fold_text[:_MAX_FOLD_CHARS]}\n\n"
        "Write ONE updated dense summary that merges the previous summary (if any) "
        "with these newer turns. RULES:\n"
        "- Preserve concrete numbers, entities, metric/table/column names, IDs, "
        "and any decisions or conclusions reached. NEVER invent facts.\n"
        "- Keep it tight and factual — no preamble, no markdown headers, no bullet "
        "scaffolding unless it aids density. Prefer a few compact paragraphs.\n"
        "- Write it so a fresh reader of ONLY this summary plus the most recent "
        "turns could continue the conversation correctly.\n\n"
        "Return ONLY the summary text."
    )


async def _summarize(model, prev_summary: str, fold_text: str) -> str:
    """ONE cheap one-shot LLM summary. Mirrors session_summary's invocation.
    Returns the summary text, or '' on any failure."""
    prompt = _build_prompt(prev_summary, fold_text)

    def _infer() -> str:
        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker

        return LLM(model, usage_session_maker=async_session_maker).inference(
            prompt, usage_scope="rolling_compact"
        )

    try:
        raw = await asyncio.to_thread(_infer)
        return (raw or "").strip()
    except Exception:
        logger.warning("rolling_compact: summarization inference failed", exc_info=True)
        return ""


def _persist_summary(report, summary: Dict[str, Any]) -> None:
    """Write the rolling summary onto report.config (reassign so SQLAlchemy marks
    the JSON column dirty). Never raises."""
    cfg = dict(getattr(report, "config", None) or {})
    cfg["rolling_summary"] = summary
    report.config = cfg


async def maybe_compact(
    db, report, model, *, organization=None, user=None
) -> Optional[Dict[str, Any]]:
    """Fold older turns into a rolling summary when the rendered history estimate
    exceeds ``_RATIO`` of the model's context window.

    Returns ``{folded_upto_completion_id, summary_len, boundary}`` when it folded,
    else ``None`` (nothing to do / window unknown / not over budget / too few older
    turns / any error). NEVER raises.
    """
    try:
        from app.settings.hybrid_flags import flags

        if not flags.ROLLING_COMPACT:
            return None

        from app.models.llm_model import resolve_context_window

        window = resolve_context_window(model)
        if not window or int(window) <= 0:
            return None  # skip when the window is unknown
        threshold = int(int(window) * _RATIO)

        prev = get_rolling_summary(report)
        prev_text = (prev or {}).get("text", "") if prev else ""
        prev_boundary_iso = (prev or {}).get("upto_created_at") if prev else None

        report_id = str(getattr(report, "id", "") or "")
        if not report_id:
            return None

        # Only the turns NEWER than the previous summary boundary are candidates
        # for folding (older ones are already inside prev_text).
        completions = await _load_completions_after(db, report_id, prev_boundary_iso)
        turns = _render_turns(completions)

        rendered = prev_text + "\n".join(t for _, t in turns)
        if estimate_conversation_tokens(rendered) <= threshold:
            return None

        # Not enough older turns to fold beyond the raw-recent floor → nothing to gain.
        if len(turns) <= _MIN_RECENT_COMPLETIONS:
            return None

        to_fold = turns[:-_MIN_RECENT_COMPLETIONS]
        boundary_completion = to_fold[-1][0]
        fold_text = "\n\n".join(_cap_turn(t) for _, t in to_fold)

        # Resolve a cheap/small model if none handed in (mirror session_summary).
        if model is None:
            try:
                from app.services.llm_service import LLMService

                model = await LLMService().get_default_model(
                    db, organization, user, is_small=True
                )
            except Exception:
                model = None
        if model is None:
            return None

        summary = await _summarize(model, prev_text, fold_text)
        if not summary:
            return None
        if len(summary) > _MAX_SUMMARY_CHARS:
            summary = summary[:_MAX_SUMMARY_CHARS].rstrip() + " …"

        boundary_created = getattr(boundary_completion, "created_at", None)
        record = {
            "text": summary,
            "upto_completion_id": str(getattr(boundary_completion, "id", "") or ""),
            "upto_created_at": boundary_created.isoformat() if boundary_created else None,
            "created_at": datetime.utcnow().isoformat(),
        }
        _persist_summary(report, record)
        try:
            await db.commit()
        except Exception:
            logger.warning("rolling_compact: commit failed", exc_info=True)
            try:
                await db.rollback()
            except Exception:
                pass
            return None

        return {
            "folded_upto_completion_id": record["upto_completion_id"],
            "summary_len": len(summary),
            "boundary": record["upto_created_at"],
        }
    except Exception:
        logger.warning("rolling_compact: maybe_compact failed", exc_info=True)
        return None
