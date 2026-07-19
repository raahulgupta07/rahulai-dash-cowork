"""
Ambiguity gate — "ask before assuming" (R3 / AmbiSQL pattern)
============================================================

Detects underspecified / ambiguous analytics questions BEFORE the planner runs
and, when a question is genuinely ambiguous, returns a single short clarifying
question plus up to 4 quick-pick options so the user can disambiguate instead of
the agent silently guessing.

This exists because of a real bug: the chinook demo's data was re-dated to
2021-2025, but the agent assumed ``year = 2009`` (chinook's classic dates from
its training prior) and returned 0 rows. The class of failure is AmbiRef-style
underspecification — a time window with no anchor, a year/period that may not
exist in the data, a metric with multiple plausible definitions, or a named
entity value that may not match what's stored. Rather than guess, we ask.

Design rules (CLAUDE.md HARD RULES 3/4/5 + LLM = OpenRouter ONLY):
- **Flag-gated, default OFF.** Self-gates on ``flags.AMBIGUITY_GATE`` (env
  ``HYBRID_AMBIGUITY_GATE``, added to ``hybrid_flags`` by the PARENT). Referenced
  defensively via ``getattr(flags, "AMBIGUITY_GATE", False)`` so importing/calling
  this module never crashes if the flag attribute does not exist yet. OFF ->
  ``ambiguous=False`` no-op, ZERO LLM calls.
- **NEVER raises.** The whole body is wrapped in try/except; on ANY error
  (flag missing, no model, LLM failure, JSON junk, ...) it degrades to the safe
  "not ambiguous" answer so the request path is never broken.
- **OpenRouter-only.** Uses the repo's existing ``LLM(model, ...).inference(...)``
  one-shot call shape — the exact same idiom the brain modules (distiller,
  knowledge_proposer) use. The cheap/small model is resolved via
  ``LLMService().get_default_model(db, organization, None, is_small=True)`` when a
  model isn't passed in. No new client, no new dependency (stdlib + repo LLM).
- **One cheap LLM call.** Classifies the question for AmbiRef-style ambiguity and
  is told to ONLY flag genuinely ambiguous/underspecified questions; a clear
  question returns ``ambiguous=False``.

This module is INERT on its own — it does not touch the agent. The PARENT wires
``detect_ambiguity`` into ``agent_v2`` BEFORE planning (and owns the flag
plumbing in ``hybrid_flags.py`` + compose/.env).

Public surface:
    async def detect_ambiguity(db, *, organization, question, schema_summary=None,
                               data_source_hint=None, model=None) -> dict
Returns:
    {"ambiguous": bool, "kind": str | None,
     "clarifying_question": str | None, "suggested_options": list[str]}
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)

# The ambiguity kinds we ask the model to classify into. Kept as a constant so a
# caller/parent can reference the vocabulary without re-deriving it.
KINDS = (
    "missing_date_range",
    "undefined_relative_time",
    "ambiguous_metric",
    "ambiguous_entity",
)

# Cap how many quick-pick options we return (contract: up to 4).
_MAX_OPTIONS = 4

# A safe, fully-formed "not ambiguous" answer. Every error path returns a copy.
_SAFE: dict = {
    "ambiguous": False,
    "kind": None,
    "clarifying_question": None,
    "suggested_options": [],
}


def _safe_result() -> dict:
    """Return a fresh copy of the safe (not-ambiguous) result."""
    return dict(_SAFE)


# ---------------------------------------------------------------------------
# Deterministic clarify triggers (HYBRID_CLARIFY_CARD) — ZERO LLM calls.
# ---------------------------------------------------------------------------

# Output-format words: if any appear in the prompt, the user already told us how
# they want the document, so Trigger A (format ask) must NOT fire.
_FORMAT_KEYWORDS = (
    "docx", "word", "pdf", "pptx", "ppt", "slide", "deck", "presentation",
    "dashboard", "excel", "xlsx", "workbook", "csv", "in chat",
)

# A document/report ask ("write me a report", "create a summary document").
_DOC_ASK_RE = re.compile(
    r"(make|create|write|generate|produce|prepare|draft)\s+"
    r"(a|an|the|me\s+a)?\s*"
    r"(document|report|write-?up|summary\s+document)",
    re.IGNORECASE,
)

# Words that mark a data / analysis question (Trigger B only fires on these).
_ANALYSIS_KEYWORDS = (
    "analy", "data", "revenue", "sales", "trend", "chart", "dashboard",
    "report", "count", "top", "compare",
)


def deterministic_clarify(prompt: str, data_source_names: list[str]) -> Optional[dict]:
    """Deterministic (no-LLM) clarify triggers. Returns a clarify-tool payload
    ``{"questions": [{"text", "options", "multi_select"}]}`` with exactly ONE
    question, or ``None`` when nothing should be clarified.

    Trigger A (doc format) — a document/report ask that states no output format.
    Trigger B (which data) — a data/analysis ask over >=2 bound sources, none of
    which is named in the prompt. A takes precedence over B (at most one fires).

    Pure function, never raises (any error -> None).
    """
    try:
        text = (prompt or "").strip()
        if not text:
            return None
        low = text.lower()

        # Trigger A — document ask with no stated output format.
        if _DOC_ASK_RE.search(text) and not any(k in low for k in _FORMAT_KEYWORDS):
            return {
                "questions": [
                    {
                        "text": "What format do you want?",
                        "options": [
                            "Word document (.docx)",
                            "PDF report",
                            "Slide deck (.pptx)",
                            "Just answer in chat",
                        ],
                        "multi_select": False,
                    }
                ]
            }

        # Trigger B — multi-source data ask that names no source.
        names = [str(n).strip() for n in (data_source_names or []) if n and str(n).strip()]
        if len(names) >= 2 and any(k in low for k in _ANALYSIS_KEYWORDS):
            named = False
            for n in names:
                nlow = n.lower()
                if nlow and nlow in low:
                    named = True
                    break
                first = nlow.split()[0] if nlow.split() else ""
                if len(first) >= 4 and first in low:
                    named = True
                    break
            if not named:
                return {
                    "questions": [
                        {
                            "text": "Which data should I use?",
                            "options": names[:4] + ["All of them"],
                            "multi_select": False,
                        }
                    ]
                }

        return None
    except Exception:
        return None


def build_ambiguity_prompt(
    question: str,
    schema_summary: Optional[str],
    data_source_hint: Optional[str],
    answer_first: bool = False,
) -> str:
    """Compose the one-shot ambiguity-classification prompt. Pure, deterministic.

    Asks the model to flag ONLY genuinely ambiguous/underspecified questions and
    to return, when ambiguous, a single short clarifying question + up to 4
    quick-pick options. Strict single-line JSON output.

    When ``answer_first`` is True (answer-first policy active), an additional
    policy block is inserted before the final JSON-output instruction telling
    the model NOT to flag defaultable dimensions (time range, top-N, sort
    direction, grain, status, metric-proxy, entity-match) as ambiguous, since
    the agent will default and state them instead. Default False keeps the
    prompt byte-identical to prior behavior.
    """
    schema_block = (
        f"Data source schema (table/column hints):\n{schema_summary}\n\n"
        if schema_summary
        else ""
    )
    hint_block = (
        f"Data source / domain hint:\n{data_source_hint}\n\n"
        if data_source_hint
        else ""
    )
    return (
        "You are an analytics ambiguity gate. Decide whether the user's question "
        "is too AMBIGUOUS or UNDERSPECIFIED to answer correctly without guessing. "
        "If you would have to ASSUME something the user did not state (and a wrong "
        "assumption would give a wrong answer), the question is ambiguous.\n\n"
        f"{hint_block}"
        f"{schema_block}"
        f"User question:\n{question}\n\n"
        "Flag the question ONLY for one of these ambiguity kinds:\n"
        "- missing_date_range: a time/trend question with NO year or period given, "
        "OR a specific year/period that may not exist in this data (e.g. asking "
        "'for 2009' when the data could be from different years). Datasets are "
        "often re-dated — never assume the year from a dataset's name or famous "
        "defaults; if the period is unstated or unverifiable, this is ambiguous.\n"
        "- undefined_relative_time: a relative window with no fixed anchor, e.g. "
        "'this year', 'current', 'recent', 'last quarter', 'YTD' — ambiguous unless "
        "the reference point is clear.\n"
        "- ambiguous_metric: a metric whose definition could differ, e.g. 'revenue', "
        "'sales', 'growth', 'active users', 'churn' — ambiguous when multiple "
        "reasonable definitions could apply.\n"
        "- ambiguous_entity: a named value (a product, region, customer, status, "
        "category, ...) that may not match a stored value, or could refer to more "
        "than one thing.\n\n"
        + (
            "ANSWER-FIRST MODE IS ON. The agent will ANSWER using reasonable "
            "defaults and STATE them, so do NOT flag a question as ambiguous "
            "merely because one of these is unstated — the agent will default "
            "and state each:\n"
            "- Time range / period unstated or a relative window ('this "
            "year','recent','current') -> the agent uses the FULL loaded data "
            "range. Do NOT flag missing_date_range or undefined_relative_time "
            "for a merely-unstated period. (Still flag ONLY if the user names "
            "a SPECIFIC period that plainly cannot exist in this data.)\n"
            "- A metric not present in the data -> the agent uses the nearest "
            "available proxy column and names it. Do NOT flag ambiguous_metric "
            "just because a metric could be defined more than one way.\n"
            "- 'top'/'best'/'worst' with no count, unspecified sort direction, "
            "unspecified grain/scope, unspecified status/'active' filter -> the "
            "agent defaults (top 10 / descending / whole dataset / all rows). "
            "Never flag these.\n"
            "- A named filter value that may not match -> the agent runs it and "
            "reports 'no rows matched' rather than guessing. Do NOT flag "
            "ambiguous_entity for this.\n"
            "Return ambiguous=true ONLY for a genuinely UNANSWERABLE or "
            "self-contradictory request (e.g. two conflicting constraints, or "
            "a specific named period that cannot exist in the data). Everything "
            "defaultable above is NOT ambiguous in this mode.\n\n"
            if answer_first
            else ""
        )
        + "IMPORTANT:\n"
        "- Flag ONLY genuinely ambiguous/underspecified questions. If the question "
        "is clear enough to answer without guessing, it is NOT ambiguous.\n"
        "- When ambiguous, write ONE short, friendly clarifying question and up to "
        "4 quick-pick options the user can choose from. For a year/period question, "
        "suggest plausible periods and include an 'All years' / 'All time' option. "
        "Keep each option short (a few words).\n\n"
        "Return ONLY a single-line JSON object, no prose, no markdown, with this "
        "exact shape:\n"
        '{"ambiguous": true|false, "kind": "missing_date_range"|'
        '"undefined_relative_time"|"ambiguous_metric"|"ambiguous_entity"|null, '
        '"clarifying_question": "<one short question or null>", '
        '"suggested_options": ["<opt1>", "<opt2>", ...]}\n\n'
        "If the question is clear, return "
        '{"ambiguous": false, "kind": null, "clarifying_question": null, '
        '"suggested_options": []}.\n'
        "Output the JSON object ONLY."
    )


def _parse_ambiguity(text: str) -> dict:
    """Best-effort parse + normalize the model's JSON into the contract shape.

    Tolerates code fences / surrounding prose by extracting the outermost JSON
    object. On any parse failure or off-shape payload -> the safe (not-ambiguous)
    result. Never raises.
    """
    if not text:
        return _safe_result()
    cleaned = text.strip()
    # Strip a leading ```json / ``` fence if present.
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    # Extract the outermost JSON object.
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start:end + 1]
    try:
        parsed = json.loads(cleaned, strict=False)
    except Exception:
        return _safe_result()
    if not isinstance(parsed, dict):
        return _safe_result()

    # Normalize to the contract shape — only trust an explicit boolean True.
    ambiguous = parsed.get("ambiguous") is True
    if not ambiguous:
        return _safe_result()

    kind = parsed.get("kind")
    kind = kind if kind in KINDS else None

    cq = parsed.get("clarifying_question")
    clarifying_question = str(cq).strip() if cq else ""

    raw_opts = parsed.get("suggested_options")
    suggested_options: list[str] = []
    if isinstance(raw_opts, list):
        for opt in raw_opts:
            s = str(opt).strip() if opt is not None else ""
            if s:
                suggested_options.append(s)
            if len(suggested_options) >= _MAX_OPTIONS:
                break

    # A clarifying question is required for an ambiguous verdict to be useful;
    # without one we cannot actually ask, so degrade to not-ambiguous.
    if not clarifying_question:
        return _safe_result()

    return {
        "ambiguous": True,
        "kind": kind,
        "clarifying_question": clarifying_question,
        "suggested_options": suggested_options,
    }


async def detect_ambiguity(
    db: Any,
    *,
    organization: Any,
    question: str,
    schema_summary: Optional[str] = None,
    data_source_hint: Optional[str] = None,
    model: Any = None,
    answer_first: bool = False,
) -> dict:
    """Classify ``question`` for AmbiRef-style ambiguity via ONE cheap LLM call.

    Returns ``{"ambiguous", "kind", "clarifying_question", "suggested_options"}``.
    Flag-gated (default OFF -> not-ambiguous no-op, no LLM call) and NEVER raises —
    any error degrades to the safe not-ambiguous result.

    Args:
        db: async DB session (used only to resolve the cheap model when one
            isn't passed).
        organization: the org (used for model resolution + usage scoping).
        question: the user's natural-language question.
        schema_summary: optional compact schema text to ground the judgment.
        data_source_hint: optional data-source/domain hint string.
        model: an ``LLMModel`` to use; when None, the org's small/cheap default
            is resolved.
        answer_first: when True, forwarded to ``build_ambiguity_prompt`` so the
            model suppresses defaultable-dimension ambiguity. The caller
            resolves the ``flags.ANSWER_FIRST`` flag; this function does not
            read it directly. Default False = today's behavior.
    """
    try:
        # 1. Flag gate. Defensive getattr so a missing flag attr -> OFF, no crash.
        from app.settings.hybrid_flags import flags

        if not getattr(flags, "AMBIGUITY_GATE", False):
            return _safe_result()

        # 2. Need a real question to classify.
        q = (question or "").strip()
        if not q:
            return _safe_result()

        # 3. Resolve the cheap/small model if the caller didn't pass one.
        #    (get_default_model only uses db + organization; user arg unused.)
        resolved_model = model
        if resolved_model is None:
            from app.services.llm_service import LLMService

            resolved_model = await LLMService().get_default_model(
                db, organization, None, is_small=True
            )
        if resolved_model is None:
            return _safe_result()

        # 4. ONE cheap one-shot LLM call — the exact OpenRouter idiom the brain
        #    modules use: LLM(model, usage_session_maker=...).inference(prompt).
        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker

        prompt = build_ambiguity_prompt(
            q, schema_summary, data_source_hint, answer_first=answer_first
        )
        raw = (
            LLM(resolved_model, usage_session_maker=async_session_maker).inference(
                prompt,
                usage_scope="ambiguity_gate",
            )
            or ""
        ).strip()

        # 5. Parse strict JSON -> contract shape; junk -> not-ambiguous.
        return _parse_ambiguity(raw)
    except Exception as e:  # never break the request path
        logger.warning("ambiguity_gate detect_ambiguity failed: %s", e)
        return _safe_result()


if __name__ == "__main__":
    # Standalone self-test for the deterministic (no-LLM) clarify triggers.
    # Run: python3 app/ai/clarify/ambiguity_gate.py  (imports no app deps).
    def _first_text(res):
        return (res or {}).get("questions", [{}])[0].get("text") if res else None

    _cases = [
        # (prompt, source_names, expect_text_or_None, label)
        ("write me a report", [], "What format do you want?", "A: report no format"),
        ("write a word document", [], None, "A skipped: word format stated"),
        ("create a pdf report", [], None, "A skipped: pdf format stated"),
        ("compare revenue trends", ["Sales DB", "Finance DW"],
         "Which data should I use?", "B: multi-source, none named"),
        ("analyze Power BI sales", ["Power BI (User Sign-in)", "MM Conso"],
         None, "B skipped: name token present"),
        ("compare revenue trends", ["Sales DB"], None, "B skipped: single source"),
        ("say hello", ["Sales DB", "Finance DW"], None, "no trigger"),
    ]
    _ok = True
    for _p, _srcs, _exp, _label in _cases:
        _got = _first_text(deterministic_clarify(_p, _srcs))
        _pass = _got == _exp
        _ok = _ok and _pass
        print(("PASS" if _pass else "FAIL"), "|", _label, "| got=", repr(_got), "| want=", repr(_exp))
    print("ALL PASS" if _ok else "SOME FAILED")
