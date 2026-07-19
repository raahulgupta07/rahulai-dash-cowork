"""Deterministic table scoper (P6 — Track B "sources").

Given a task prompt and the active tables of the bound data sources, pick the
tables actually relevant to the task so the agent grounds on a focused subset
instead of the whole schema. Pure keyword scoring, no LLM. Fail-soft.

Design contract (mirrors source_picker / source_resolver):

  * NEVER imports or gates on ``hybrid_flags`` — the caller owns the gate.
  * NEVER raises. Any error → an empty scope (caller adds no grounding).
  * Pure function of its arguments — no DB, no state.

Only narrows on a PROPER SUBSET: if every table matches, or none does, it
returns ``[]`` (meaning "don't narrow" — the caller leaves the task untouched),
so a task that names no table and one that names all tables both stay
byte-identical to the un-scoped run.
"""
from __future__ import annotations

from typing import Optional

# Reuse the picker's tokenizer so scoring is consistent across P5 and P6.
try:
    from app.ai.runner.source_picker import _tokens
except Exception:  # pragma: no cover - defensive import
    def _tokens(text: Optional[str]) -> set:  # type: ignore
        if not text:
            return set()
        out = "".join(c if c.isalnum() else " " for c in str(text).lower()).split()
        return {t for t in out if len(t) > 2}


def scope_tables(
    *,
    prompt: str,
    tables: list,
    max_tables: int = 12,
    min_score: int = 1,
) -> list:
    """Return the names of the tables most relevant to ``prompt``.

    ``tables`` = list of dicts with at least ``name`` (optional ``description``).
    Returns a subset of names, best match first. ``[]`` = "don't narrow"
    (nothing matched, or everything matched). Deterministic, never raises.
    """
    try:
        catalog = [t for t in (tables or []) if isinstance(t, dict) and t.get("name")]
        if len(catalog) <= 1:
            return []  # nothing to narrow

        p_tokens = _tokens(prompt)
        if not p_tokens:
            return []

        scored = []
        for t in catalog:
            toks = _tokens(t.get("name")) | _tokens(t.get("description"))
            score = len(p_tokens & toks)
            if score >= min_score:
                scored.append((score, t["name"]))

        # Proper-subset gate: no hint if nothing or everything matched.
        if not scored or len(scored) >= len(catalog):
            return []

        ordered = [name for _, name in sorted(scored, key=lambda x: -x[0])]
        return ordered[:max_tables]
    except Exception:
        return []
