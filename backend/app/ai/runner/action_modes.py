"""Per-action permission modes (Codex-style Suggest / Auto).

Org-level ``action_mode`` in ``organization_settings.config``:
  * ``auto``    — today's behaviour: executing forks run immediately (default).
  * ``suggest`` — the agent PROPOSES what it would run and waits for a human to
                  approve ("run it") before executing.

Only the *executing* forks in the report-chat stream gate on this — the coder
lane (isolated sandbox run) and the department-exec team fanout. The analyst
planner path is read-only analytics and stays UNGATED.

Storage note: ``organization_settings.config`` is a plain ``json`` column and the
GET /organization/settings route serializes it through a whitelisting pydantic
schema (undeclared keys are stripped). So ``action_mode`` is read here directly
from the DB config (the same way hybrid_overrides are read at boot) and set via
SQL / a direct config write — there is no whitelisted settings-API field for it.
Everything is fail-soft: any error resolves to ``auto`` (today's behaviour).
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_APPROVE_PREFIXES = ("run it", "approve", "run:")


async def read_action_mode(session, organization) -> str:
    """Return the org's action_mode ('auto' | 'suggest'). Fail-soft -> 'auto'."""
    try:
        from sqlalchemy import select
        from app.models.organization_settings import OrganizationSettings
        row = (await session.execute(
            select(OrganizationSettings).where(
                OrganizationSettings.organization_id == str(organization.id)
            )
        )).scalars().first()
        cfg = getattr(row, "config", None)
        if isinstance(cfg, dict):
            mode = str(cfg.get("action_mode") or "").strip().lower()
            if mode in ("auto", "suggest"):
                return mode
    except Exception:
        logger.debug("action_modes: read_action_mode failed", exc_info=True)
    return "auto"


def is_approval(prompt: str) -> bool:
    """True when the user's message reads as an approval of a pending proposal."""
    p = (prompt or "").strip().lower()
    return any(p.startswith(pre) for pre in _APPROVE_PREFIXES)


async def find_pending_action(session, report_id, exclude_ids: List[str]) -> Optional[Dict[str, Any]]:
    """The most recent prior system completion's ``pending_action``, if any.

    Scans the last few completions in this report (excluding the current turn's
    two rows) for a persisted proposal. Fail-soft -> None.
    """
    try:
        from sqlalchemy import select
        from app.models.completion import Completion
        ex = {str(x) for x in (exclude_ids or [])}
        rows = (await session.execute(
            select(Completion)
            .where(Completion.report_id == str(report_id))
            .order_by(Completion.created_at.desc())
            .limit(6)
        )).scalars().all()
        for c in rows:
            if str(c.id) in ex:
                continue
            comp = c.completion if isinstance(c.completion, dict) else None
            pa = comp.get("pending_action") if comp else None
            if isinstance(pa, dict) and pa.get("instruction"):
                return pa
    except Exception:
        logger.debug("action_modes: find_pending_action failed", exc_info=True)
    return None


def proposal_text(kind: str, instruction: str, department: Optional[str] = None) -> str:
    """Human-readable proposal body for a gated action."""
    instruction = (instruction or "").strip()
    if kind == "dept" and department:
        lead = f"I'd handle this with the **{department}** department team:"
    else:
        lead = "I'd run this as a code / file task in the isolated sandbox:"
    return (
        f"**Proposed action — approval needed**\n\n"
        f"{lead}\n\n"
        f"> {instruction}\n\n"
        f"Reply `run it` to execute."
    )
