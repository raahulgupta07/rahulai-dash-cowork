"""Passive Training Review Inbox — aggregate, from NORMAL usage, the four things
the old training-session buttons surfaced. Read-only, fail-soft, flag-gated by the
caller (``flags.CONTINUOUS_TRAINING``).

Four sections, each drawn from real product data (no separate training screen):
  - negative feedback   -> ``CompletionFeedback.direction == -1``
  - low-confidence      -> ``Completion.response_score < 3``
  - pending knowledge   -> pending Semantic/Metric/Query proposals (distiller output)
  - conflicts           -> LIGHT heuristic: same-data-source published Instructions
                           with high word-overlap yet differing text

Everything is org-scoped and preferentially scoped to the report's own data
source(s). Every section is independently try/wrapped so one failing section
returns empty rather than 500-ing the whole call. This module NEVER writes.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

_CAP = 20

# The agent answer is stored with an internal plan scaffold prepended, e.g.
#   **📋 Task plan ✓** {"tasks": [{"title": ...}, ...]}\n\n<real answer>
# The inbox must show the REAL answer, not the plan JSON. This matches the
# "**...Task plan...**" marker and the brace-balanced JSON object that follows.
_PLAN_MARK = re.compile(r"\*\*[^*]{0,40}?task plan[^*]{0,20}?\*\*\s*", re.IGNORECASE)


def _strip_plan_block(text: Any) -> str:
    """Remove any internal '**📋 Task plan …**' marker + the JSON object that
    follows it, returning just the human-readable answer. Brace-balanced so a
    nested tasks array is consumed whole. Fail-soft — returns input on trouble."""
    try:
        s = str(text or "")
    except Exception:
        return ""
    try:
        while True:
            m = _PLAN_MARK.search(s)
            if not m:
                break
            start, j = m.start(), m.end()
            # skip whitespace to the JSON object (if any) after the marker
            while j < len(s) and s[j] in " \t\r\n":
                j += 1
            if j < len(s) and s[j] == "{":
                depth, k = 0, j
                while k < len(s):
                    if s[k] == "{":
                        depth += 1
                    elif s[k] == "}":
                        depth -= 1
                        if depth == 0:
                            k += 1
                            break
                    k += 1
                s = s[:start] + s[k:]
            else:
                s = s[:start] + s[m.end():]
    except Exception:
        return str(text or "")
    return s.strip()


def _is_clarify(question: Any) -> bool:
    """True for the agent's own clarify-question turns ('Q: … A: …') — those are
    not teachable answers and only add noise to the low-confidence list."""
    try:
        s = str(question or "").strip()
    except Exception:
        return False
    return s[:2].upper() == "Q:" and " A:" in s


def _iso(dt: Any) -> Optional[str]:
    try:
        return dt.isoformat() if dt is not None else None
    except Exception:
        return None


def _excerpt(text: Any, limit: int = 180) -> str:
    try:
        s = str(text or "").strip().replace("\n", " ")
    except Exception:
        return ""
    if len(s) > limit:
        return s[: limit - 1].rstrip() + "…"
    return s


def _jaccard(a: str, b: str) -> float:
    """Token-set Jaccard overlap of two texts (lowercased word sets)."""
    try:
        ta = {w for w in "".join(c if c.isalnum() else " " for c in a.lower()).split() if len(w) > 2}
        tb = {w for w in "".join(c if c.isalnum() else " " for c in b.lower()).split() if len(w) > 2}
        if not ta or not tb:
            return 0.0
        inter = len(ta & tb)
        union = len(ta | tb)
        return inter / union if union else 0.0
    except Exception:
        return 0.0


async def _report_data_source_ids(db: AsyncSession, report_id: str) -> list[str]:
    """Data source ids linked to this report (may be empty -> caller falls back to org)."""
    try:
        from app.models.report_data_source_association import report_data_source_association as rda
        rows = (
            await db.execute(
                select(rda.c.data_source_id).where(rda.c.report_id == report_id)
            )
        ).all()
        return [r[0] for r in rows if r[0]]
    except Exception:
        logger.exception("training_inbox: report data source lookup failed")
        return []


def _report_ids_for_ds_subquery(ds_ids: list[str]):
    from app.models.report_data_source_association import report_data_source_association as rda
    return select(rda.c.report_id).where(rda.c.data_source_id.in_(ds_ids))


async def _negative_feedback(db: AsyncSession, org_id: str, ds_ids: list[str]) -> list[dict]:
    from app.models.completion_feedback import CompletionFeedback
    from app.models.completion import Completion
    from app.ai.brain.qa_pair import resolve_qa_pair

    stmt = (
        select(CompletionFeedback, Completion)
        .join(Completion, Completion.id == CompletionFeedback.completion_id)
        .where(
            CompletionFeedback.organization_id == org_id,
            CompletionFeedback.direction == -1,
        )
        .order_by(CompletionFeedback.created_at.desc())
        .limit(_CAP)
    )
    if ds_ids:
        stmt = stmt.where(Completion.report_id.in_(_report_ids_for_ds_subquery(ds_ids)))

    items: list[dict] = []
    for fb, comp in (await db.execute(stmt)).all():
        question, answer = "", ""
        try:
            question, answer = await resolve_qa_pair(db, comp)
        except Exception:
            pass
        items.append({
            "id": fb.id,
            "question": _excerpt(question, 200) or (_excerpt(fb.message, 200) if fb.message else ""),
            "answer_excerpt": _excerpt(_strip_plan_block(answer)),
            "when": _iso(fb.created_at),
        })
    return items


async def _low_confidence(db: AsyncSession, org_id: str, ds_ids: list[str]) -> list[dict]:
    from app.models.completion import Completion
    from app.models.report import Report
    from app.ai.brain.qa_pair import resolve_qa_pair

    stmt = (
        select(Completion)
        .join(Report, Report.id == Completion.report_id)
        .where(
            Report.organization_id == org_id,
            Completion.response_score.isnot(None),
            Completion.response_score < 3,
        )
        .order_by(Completion.created_at.desc())
        .limit(_CAP)
    )
    if ds_ids:
        stmt = stmt.where(Completion.report_id.in_(_report_ids_for_ds_subquery(ds_ids)))

    items: list[dict] = []
    hidden = 0
    for comp in (await db.execute(stmt)).scalars().all():
        question, answer = "", ""
        try:
            question, answer = await resolve_qa_pair(db, comp)
        except Exception:
            pass
        # C: drop the agent's own clarify-question turns — not teachable.
        if _is_clarify(question):
            hidden += 1
            continue
        clean = _strip_plan_block(answer)
        # A produced-nothing turn (plan ran, no narrative) has no teachable answer.
        if not clean:
            hidden += 1
            continue
        items.append({
            "id": comp.id,
            "question": _excerpt(question, 200),
            "answer_excerpt": _excerpt(clean),
            "when": _iso(comp.created_at),
        })
    return {"items": items, "hidden": hidden}


async def _pending_knowledge(db: AsyncSession, org_id: str, ds_ids: list[str]) -> list[dict]:
    from app.models.semantic_table import SemanticTable
    from app.models.metric_definition import MetricDefinition
    from app.models.query_library import QueryLibraryItem
    from app.ai.brain.knowledge_proposer import read_evidence

    specs = [
        ("semantic", SemanticTable, lambda r: r.description or r.table_name or ""),
        ("metric", MetricDefinition, lambda r: r.definition or r.name or ""),
        ("query", QueryLibraryItem, lambda r: r.name or r.sql_text or ""),
    ]

    items: list[dict] = []
    for kind, model, text_of in specs:
        try:
            stmt = (
                select(model)
                .where(model.organization_id == org_id, model.status == "pending")
                .order_by(model.created_at.desc())
                .limit(_CAP)
            )
            if ds_ids:
                stmt = stmt.where(model.data_source_id.in_(ds_ids))
            for r in (await db.execute(stmt)).scalars().all():
                why = None
                try:
                    why = read_evidence(r)
                except Exception:
                    pass
                items.append({
                    "id": r.id,
                    "kind": kind,
                    "text": _excerpt(text_of(r)),
                    "why": why,
                })
        except Exception:
            logger.exception("training_inbox: pending %s query failed", kind)
    return items[:_CAP]


async def _conflicts(db: AsyncSession, org_id: str, ds_ids: list[str]) -> list[dict]:
    """LIGHT heuristic: among the org's active/published instructions bound to the
    report's data source, flag pairs on the SAME data source with high word-overlap
    yet differing text. No LLM. Best-effort — returns [] on any trouble."""
    from app.models.instruction import Instruction, instruction_data_source_association as ida

    stmt = (
        select(Instruction.id, Instruction.text, ida.c.data_source_id)
        .join(ida, ida.c.instruction_id == Instruction.id)
        .where(
            Instruction.organization_id == org_id,
            Instruction.status.in_(["published", "approved"]),
        )
    )
    if ds_ids:
        stmt = stmt.where(ida.c.data_source_id.in_(ds_ids))

    by_ds: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for iid, text, dsid in (await db.execute(stmt)).all():
        if text and text.strip():
            by_ds[dsid].append((iid, text))

    items: list[dict] = []
    for dsid, lst in by_ds.items():
        lst = lst[:40]  # bound the O(n^2) pair scan per data source
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a_id, a_text = lst[i]
                b_id, b_text = lst[j]
                if a_text.strip() == b_text.strip():
                    continue  # identical duplicate, not a *differing* conflict
                sim = _jaccard(a_text, b_text)
                if sim >= 0.6:
                    items.append({
                        "id": f"{a_id}:{b_id}",
                        "a": _excerpt(a_text, 160),
                        "b": _excerpt(b_text, 160),
                        "reason": f"~{int(sim * 100)}% word overlap but differing wording on the same data source",
                    })
                    if len(items) >= _CAP:
                        return items
    return items[:_CAP]


async def build_training_inbox(db: AsyncSession, *, report_id: str, organization: Any) -> dict:
    """Assemble the four passive-review sections for a report. Read-only, per-section
    fail-soft. The caller has already gated on ``flags.CONTINUOUS_TRAINING``."""
    org_id = str(organization.id)
    ds_ids = await _report_data_source_ids(db, report_id)

    async def _safe(coro):
        try:
            return await coro
        except Exception:
            logger.exception("training_inbox: section failed for report %s", report_id)
            return []

    negative = await _safe(_negative_feedback(db, org_id, ds_ids))
    low_conf_raw = await _safe(_low_confidence(db, org_id, ds_ids))
    pending = await _safe(_pending_knowledge(db, org_id, ds_ids))
    conflicts = await _safe(_conflicts(db, org_id, ds_ids))

    # _low_confidence returns {items, hidden}; _safe fallback is a bare list.
    if isinstance(low_conf_raw, dict):
        low_conf = low_conf_raw.get("items", [])
        low_hidden = int(low_conf_raw.get("hidden", 0) or 0)
    else:
        low_conf, low_hidden = (low_conf_raw or []), 0

    return {
        "enabled": True,
        "counts": {
            "negative": len(negative),
            "low_confidence": len(low_conf),
            "pending_knowledge": len(pending),
            "conflicts": len(conflicts),
        },
        "sections": [
            {"key": "negative", "label": "Negative feedback", "items": negative, "actionable": True},
            {"key": "low_confidence", "label": "Low-confidence answers", "items": low_conf, "actionable": True, "hidden": low_hidden},
            {"key": "pending_knowledge", "label": "Proposed knowledge (from your chats)", "items": pending, "actionable": True},
            {"key": "conflicts", "label": "Possible instruction conflicts", "items": conflicts},
        ],
    }


async def apply_inbox_action(
    db: AsyncSession,
    *,
    organization: Any,
    section: str,
    item_id: str,
    action: str,
    kind: Optional[str] = None,
) -> dict:
    """Apply an Approve/Dismiss to one inbox item (org-scoped, fail-soft). Both
    actions REMOVE the item from the inbox; approve additionally teaches where the
    section supports it (pending knowledge → status approved). NEVER raises."""
    org_id = str(organization.id)
    act = (action or "").lower()
    if act not in ("approve", "dismiss"):
        return {"ok": False, "error": "bad_action"}
    try:
        if section == "low_confidence":
            from app.models.completion import Completion
            from app.models.report import Report
            comp = (await db.execute(
                select(Completion)
                .join(Report, Report.id == Completion.report_id)
                .where(Completion.id == item_id, Report.organization_id == org_id)
            )).scalars().first()
            if comp is None:
                return {"ok": False, "error": "not_found"}
            # Reviewed either way → lift the score out of the <3 low-confidence band.
            comp.response_score = 5 if act == "approve" else 3
            await db.commit()
            return {"ok": True}

        if section == "negative":
            from app.models.completion_feedback import CompletionFeedback
            fb = (await db.execute(
                select(CompletionFeedback).where(
                    CompletionFeedback.id == item_id,
                    CompletionFeedback.organization_id == org_id,
                )
            )).scalars().first()
            if fb is None:
                return {"ok": False, "error": "not_found"}
            # approve = the answer was actually fine (clear the downvote);
            # dismiss = reviewed, drop the signal. Either way it leaves direction==-1.
            fb.direction = 1 if act == "approve" else 0
            await db.commit()
            return {"ok": True}

        if section == "pending_knowledge":
            from app.models.semantic_table import SemanticTable
            from app.models.metric_definition import MetricDefinition
            from app.models.query_library import QueryLibraryItem
            model = {"semantic": SemanticTable, "metric": MetricDefinition, "query": QueryLibraryItem}.get(kind or "")
            if model is None:
                return {"ok": False, "error": "bad_kind"}
            row = (await db.execute(
                select(model).where(model.id == item_id, model.organization_id == org_id)
            )).scalars().first()
            if row is None:
                return {"ok": False, "error": "not_found"}
            row.status = "approved" if act == "approve" else "rejected"
            await db.commit()
            return {"ok": True}
    except Exception:
        logger.exception("training_inbox: action failed (%s/%s/%s)", section, item_id, act)
        try:
            await db.rollback()
        except Exception:
            pass
        return {"ok": False, "error": "failed"}
    return {"ok": False, "error": "unknown_section"}
