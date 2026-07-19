"""canonical_roles — a small, stable taxonomy of sub-agent role types (P2 of the
agentic merge).

The team can be assembled two ways today: the caller-supplied ``run_team`` roster
(model proposes ``{key,name,department,task,lane}``) or the LLM auto-team designer
(``design_team`` freely invents role names, ``department="auto"``). Both leave two
things fuzzy:

  * **lane** — only set when the designer/caller explicitly tags ``lane="coder"``;
    a role plainly about writing & running code (name "Data Cleaner", goal "write
    a python script to reshape the CSV") slips through as a native analyst.
  * **department** — ``"auto"`` / blank on designed roles, so the department skill
    hint is empty even when the role clearly belongs to Analytics / Documents.

``enrich_roles`` maps each role onto the nearest canonical type and fills ONLY the
gaps: a coder lane it can confidently detect (gated on ``allow_coder``), and a
department when the role left it ``auto``/blank. It never overrides an explicit
lane or department the caller set, never drops a role, and never raises. Gated by
``HYBRID_CANONICAL_ROLES`` at the call site → OFF is byte-identical.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Canonical role types, most-specific first (coder wins ties so a code task never
# resolves to a generic analyst). ``department`` = a real skill category consumed
# by ``_skills_for_department`` (None = no department scoping). ``lane`` = the
# execution lane; only "coder" is special today.
CANONICAL_ROLES: List[Dict[str, Any]] = [
    {
        "key": "coder",
        "lane": "coder",
        "department": None,
        "keywords": (
            "coder", "code", "script", "python", "sandbox", "program",
            "engineer", "clean data", "data clean", "transform file",
            "reshape", "etl", "parse", "scrape", "automation", "notebook",
            "build a file", "generate file", "wrangle",
        ),
    },
    {
        "key": "data_analyst",
        "lane": None,
        "department": "Analytics",
        "keywords": (
            "analyst", "analys", "sql", "query", "metric", "kpi", "revenue",
            "forecast", "trend", "aggregate", "cohort", "segment", "pull data",
        ),
    },
    {
        "key": "visualizer",
        "lane": None,
        "department": "Analytics",
        "keywords": ("chart", "visual", "dashboard", "plot", "graph", "viz"),
    },
    {
        "key": "writer",
        "lane": None,
        "department": "Documents",
        "keywords": (
            "writer", "narrat", "summar", "report", "document", "draft",
            "explain", "memo", "write-up", "write up", "brief",
        ),
    },
    {
        "key": "researcher",
        "lane": None,
        "department": None,
        "keywords": (
            "research", "investigat", "gather", "explore", "source", "background",
        ),
    },
    {
        "key": "reviewer",
        "lane": None,
        "department": None,
        "keywords": ("review", "verify", "validate", "check", "audit", "critique", "qa"),
    },
]

_BLANK_DEPARTMENTS = {"", "auto", "none", "null"}


def resolve_canonical_role(
    name: str, goal: str, *, allow_coder: bool = False
) -> Optional[Dict[str, Any]]:
    """Map ``(name, goal)`` onto the nearest canonical role type.

    Returns ``{"canonical_key","department","lane"}`` for the best keyword match,
    or ``None`` when nothing matches (leave the role untouched). The ``coder`` type
    is only eligible when ``allow_coder`` is True. Never raises.
    """
    try:
        text = f"{name or ''} {goal or ''}".lower()
        if not text.strip():
            return None
        best: Optional[Dict[str, Any]] = None
        best_score = 0
        for cr in CANONICAL_ROLES:
            if cr["key"] == "coder" and not allow_coder:
                continue
            score = sum(1 for kw in cr["keywords"] if kw in text)
            if score > best_score:
                best_score = score
                best = cr
        if not best or best_score <= 0:
            return None
        return {
            "canonical_key": best["key"],
            "department": best["department"],
            "lane": best["lane"],
        }
    except Exception:  # pragma: no cover — resolution must never break the team
        logger.debug("resolve_canonical_role failed", exc_info=True)
        return None


def enrich_roles(
    roles: List[Dict[str, Any]], *, allow_coder: bool = False
) -> List[Dict[str, Any]]:
    """Fill each role's gaps from its canonical type; preserve everything explicit.

    For every role: stamp ``canonical`` (the resolved type key) and, ONLY when the
    caller/designer left them blank, fill ``lane`` (coder, gated on ``allow_coder``)
    and ``department`` (when it was ``auto``/blank). An explicit lane or department
    is never overridden. Roles that resolve to nothing pass through unchanged. Never
    raises — on any error the input list is returned as-is.
    """
    if not roles:
        return roles
    try:
        out: List[Dict[str, Any]] = []
        for role in roles:
            if not isinstance(role, dict):
                out.append(role)
                continue
            r = dict(role)
            match = resolve_canonical_role(
                str(r.get("name") or r.get("key") or ""),
                str(r.get("task") or r.get("goal") or ""),
                allow_coder=allow_coder,
            )
            if match:
                r["canonical"] = match["canonical_key"]
                # Fill a coder lane only if not already laned (preserve explicit).
                if (
                    allow_coder
                    and match["lane"] == "coder"
                    and not str(r.get("lane") or "").strip()
                ):
                    r["lane"] = "coder"
                # Fill department only when it was left auto/blank.
                dept = str(r.get("department") or "").strip().lower()
                if dept in _BLANK_DEPARTMENTS and match["department"]:
                    r["department"] = match["department"]
            out.append(r)
        return out
    except Exception:  # pragma: no cover
        logger.debug("enrich_roles failed", exc_info=True)
        return roles
