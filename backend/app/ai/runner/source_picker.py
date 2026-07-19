"""Deterministic source picker (P5 — Track B "sources").

Given a task prompt and the normalized source catalog produced by
``source_resolver.resolve_sources``, pick the relevant subset so a
non-technical user never has to choose data sources. Pure keyword scoring, no
LLM. Fail-soft.

Design contract (mirrors lane_router / source_resolver):

  * NEVER imports or gates on ``hybrid_flags`` — the caller owns the gate.
  * NEVER raises. Any error → an empty pick (caller keeps its own behaviour).
  * Pure function of its arguments — no DB, no state.

Scoring: tokenize the prompt, score each source by how many of its own tokens
(drawn from name + description + table names) the prompt mentions, with a small
bonus for whole-source-name / exact-name hits. Sources scoring at least the
threshold are returned, best first, capped at ``max_pick``. If NOTHING scores
(the prompt names no source), fall back to every source that is actually ready
to query (files, or data sources with a table) up to the cap — an autonomous
task with no stated source should still get its data, not run blind.
"""
from __future__ import annotations

from typing import Optional

# Generic words that must never make a source "match" a prompt.
_STOP = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "for", "in", "on", "by", "with",
    "from", "into", "as", "at", "is", "are", "be", "this", "that", "these",
    "those", "it", "its", "my", "our", "your", "me", "us", "we", "you",
    "data", "source", "sources", "table", "tables", "file", "files", "report",
    "reports", "please", "show", "give", "get", "make", "build", "create",
    "analyze", "analyse", "summarize", "summary", "use", "using", "all", "any",
})


def _tokens(text: Optional[str]) -> set:
    if not text:
        return set()
    out = "".join(c if c.isalnum() else " " for c in str(text).lower()).split()
    return {t for t in out if len(t) > 2 and t not in _STOP}


def _source_tokens(source: dict) -> set:
    """Own identifying tokens for a source: name + description + table names."""
    toks = set()
    toks |= _tokens(source.get("name"))
    toks |= _tokens(source.get("description"))
    for tn in source.get("table_names") or []:
        toks |= _tokens(tn)
    return toks


def _is_ready(source: dict) -> bool:
    """A source that can actually be queried now (has data)."""
    if source.get("kind") == "file":
        return True
    tc = source.get("table_count")
    return isinstance(tc, int) and tc > 0


def pick_sources(
    *,
    prompt: str,
    sources: list,
    max_pick: int = 5,
    min_score: int = 1,
) -> list:
    """Return the ``id``s of the sources most relevant to ``prompt``.

    Deterministic, never raises. Empty list = "picked nothing" (caller keeps its
    own source selection). Best match first.
    """
    try:
        catalog = [s for s in (sources or []) if isinstance(s, dict) and s.get("id")]
        if not catalog:
            return []

        p_tokens = _tokens(prompt)
        p_text = (prompt or "").lower()

        scored = []
        for s in catalog:
            s_tokens = _source_tokens(s)
            overlap = len(p_tokens & s_tokens)
            score = overlap
            # Exact source-name mention is a strong signal.
            name = (s.get("name") or "").strip().lower()
            if name and len(name) > 2 and name in p_text:
                score += 3
            if score > 0:
                scored.append((score, s))

        matched = [s for score, s in sorted(scored, key=lambda x: -x[0]) if score >= min_score]
        if matched:
            return [s["id"] for s in matched[:max_pick]]

        # Nothing named → give an autonomous task its ready data rather than none.
        ready = [s for s in catalog if _is_ready(s)]
        return [s["id"] for s in ready[:max_pick]]
    except Exception:
        return []
