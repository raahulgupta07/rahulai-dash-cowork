"""LLM auto-team designer (HYBRID_AUTO_TEAM).

Two fail-soft coroutines that let the LLM design its OWN team + pick its OWN
skills, replacing the fixed department-template path in ``run_team_fanout``:

  * ``design_team``          — ONE LLM call reads the task and freely COMPOSES a
                               small set of roles (not from a fixed Data/Analysis/
                               Deck template), each ``{name, goal, depends_on}``.
  * ``pick_skills_for_role`` — for a role's goal, retrieve the org's visible
                               skills and rank them by relevance (reusing the
                               repo's existing skill retrieval + Jaccard ranking),
                               returning the top-K skills in the SAME dict shape
                               ``_run_role`` already consumes for a role's skills.

Both are additive + FAIL-SOFT: on ANY error / empty result they return an empty
list so the caller falls through to the EXISTING department-template behavior.
Never raises into the caller. Reuses the orchestrator's OpenRouter ``_llm_infer``
(OpenRouter is the only sanctioned LLM path) and its robust JSON parse — no new
LLM client, no new embeddings.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_MAX_ROLES_CEIL = 6          # hard ceiling regardless of caller-supplied max
_ROLE_SKILL_CAP = 6          # default skills surfaced per role


async def design_team(
    task_text: str,
    *,
    model,
    db=None,
    organization=None,
    max_roles: int = 5,
    allow_coder: bool = False,
) -> List[Dict[str, Any]]:
    """ONE LLM call → a freely-composed list of roles for ``task_text``.

    Returns ``[{"name": str, "goal": str, "depends_on": [str, ...], "lane": str|None},
    ...]`` capped at ``max_roles``. The roles are invented for THIS task (not a
    fixed department template). ``db`` / ``organization`` are accepted for
    signature parity and future grounding; the design itself needs only the task
    text.

    ``allow_coder`` (default False → byte-identical prompt/output): when True, the
    designer may mark a role with ``"lane":"coder"`` for steps that need to write &
    run code or transform files, and that role runs on the isolated sandbox.

    FAIL-SOFT: empty/blank task, an LLM/parse failure, or a non-list reply -> ``[]``
    so the caller falls back to the existing behavior. Never raises.
    """
    task = (task_text or "").strip()
    if not task:
        return []
    try:
        cap = max(1, min(int(max_roles or 5), _MAX_ROLES_CEIL))
    except Exception:
        cap = 5

    try:
        # Reuse the orchestrator's OpenRouter inference + robust JSON extraction.
        from app.ai.runner.orchestrator import _llm_infer, _extract_json

        coder_hint = ""
        coder_example = ""
        if allow_coder:
            coder_hint = (
                "If a role must WRITE & RUN code, clean/reshape a raw file, or build "
                'an artifact beyond SQL queries and charts, mark it `"lane":"coder"` '
                "— it runs in an isolated sandbox with the uploaded files. Analyst "
                'roles (querying data, charts, narrative) omit `lane` or use "native".\n'
            )
            coder_example = (
                ',{"name":"Data Cleaner","goal":"Dedupe and normalize the uploaded '
                'CSVs into one clean table.","depends_on":[],"lane":"coder"}'
            )

        prompt = (
            "You are an orchestrator assembling the SMALLEST effective team of "
            "specialist sub-agents to accomplish a task. Freely INVENT each role "
            "from the task itself — do NOT force a fixed template. Give every role "
            "a short human name and a concrete, self-contained goal. Use "
            "`depends_on` (a list of the OTHER roles' names) only when a role "
            "genuinely needs another role's output first; independent roles have "
            "an empty list and run in parallel.\n"
            + coder_hint
            + f"Return AT MOST {cap} roles.\n\n"
            f"Task:\n{task}\n\n"
            'Respond ONLY with a JSON array, e.g. '
            '[{"name":"Revenue Analyst","goal":"Pull Q3 revenue by region.",'
            '"depends_on":[]},{"name":"Narrator","goal":"Explain the drivers.",'
            '"depends_on":["Revenue Analyst"]}'
            + coder_example
            + "]."
        )
        raw = await _llm_infer(model, prompt)
        parsed = _extract_json(raw)
        if not isinstance(parsed, list):
            return []

        roles: List[Dict[str, Any]] = []
        seen: set = set()
        for item in parsed:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or item.get("role") or "").strip()
            goal = str(
                item.get("goal") or item.get("task") or item.get("objective") or ""
            ).strip()
            if not name or not goal:
                continue
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            dep_raw = item.get("depends_on") or item.get("dependencies") or []
            if isinstance(dep_raw, str):
                dep_raw = [dep_raw]
            depends_on = [
                str(d).strip()
                for d in (dep_raw if isinstance(dep_raw, (list, tuple, set)) else [])
                if str(d).strip()
            ]
            lane = None
            if allow_coder:
                lane_raw = str(item.get("lane") or "").strip().lower()
                if lane_raw == "coder":
                    lane = "coder"
            roles.append(
                {"name": name, "goal": goal, "depends_on": depends_on, "lane": lane}
            )
            if len(roles) >= cap:
                break
        return roles
    except Exception as e:  # never raise into the team — caller falls back
        logger.warning("design_team failed: %s", e)
        return []


async def pick_skills_for_role(
    role_goal: str,
    *,
    db,
    organization,
    user=None,
    model,
    k: int = _ROLE_SKILL_CAP,
) -> List[Dict[str, Any]]:
    """Pick the skills a role's goal needs from the org's visible skill catalog.

    Reuses the EXISTING skill retrieval (``list_visible_skills``, planner-facing)
    and the repo's established relevance ranking (``skill_context_builder._rank_skills``
    token-Jaccard) — no new embeddings. Returns up to ``k`` skills in the SAME
    dict shape ``_skills_for_department`` returns / ``_run_role`` consumes
    (``{"id","name","description","scope","category","origin"}``), so the caller
    can drop the result straight into the role's skill slot.

    FAIL-SOFT: no db, no goal, the Skills flag off, or any error -> ``[]``. Never
    raises.
    """
    goal = (role_goal or "").strip()
    if not goal or db is None:
        return []
    try:
        limit = max(1, int(k or _ROLE_SKILL_CAP))
    except Exception:
        limit = _ROLE_SKILL_CAP

    try:
        from app.ai.skills.loader import list_visible_skills

        organization_id = getattr(organization, "id", None)
        user_id = getattr(user, "id", None)

        skills = await list_visible_skills(
            db,
            organization_id=organization_id,
            user_id=user_id,
            for_model=True,
        )
    except Exception as e:  # never break the team on a skills read
        logger.debug("pick_skills_for_role skills read failed: %s", e)
        return []

    if not skills:
        return []

    # Rank by relevance to the role's goal using the repo's existing ranker.
    try:
        from app.ai.context.builders.skill_context_builder import _rank_skills

        return _rank_skills(goal, skills, limit)
    except Exception as e:
        logger.debug("pick_skills_for_role ranking failed: %s", e)
        # Fall back to the loader's own order (hit_count desc, name), capped.
        return skills[:limit]
