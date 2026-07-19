"""Deterministic generality gate for agent-authored instructions (upstream #696).

Rejects one-off, prompt-parroting rules before they pollute the instruction base.
Pure + fast: no LLM call, no DB hit. Called from create_instruction / edit_instruction
ONLY when ``flags.INSTR_CATALOG`` is on (the tools own that gate).

Design bias: false rejections are worse than false accepts, so every heuristic is
conservative — when a signal is ambiguous the gate ACCEPTS. It fires only on clear
one-off shapes: a fragment too short to be a rule, a specific date + numeric result
(a single answer value), or text that mostly restates the current user question.
"""
from __future__ import annotations

import re
from typing import Optional, Set, Tuple, Any, Dict

# Minimal stopword set (independent of the context-builder's copy on purpose —
# this module must stay import-light and dependency-free).
_STOPWORDS = {
    "the", "a", "an", "of", "and", "for", "to", "in", "by", "with", "on",
    "is", "are", "be", "this", "that", "it", "as", "at", "from", "or",
    "what", "how", "when", "when", "where", "why", "which", "who", "can", "will",
    "should", "would", "could", "have", "has", "had", "do", "does", "did",
    "i", "you", "we", "they", "he", "she", "my", "your", "our", "their",
    "me", "us", "them", "all", "any", "no", "not", "but", "if", "please",
    "show", "get", "find", "give", "tell", "list", "display", "want", "need",
}

_WORD_RE = re.compile(r"[A-Za-z0-9']+")

# A specific calendar date (2024-03-15, 3/15/2024, March 15 2024 / 15 March 2024).
_DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}"
    r"|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b",
    re.IGNORECASE,
)

# A number that looks like a computed RESULT (grouped thousands, a decimal, or a
# 3+ digit integer). Deliberately NOT tripped by small codes like status=1/2/3.
_RESULT_NUM_RE = re.compile(r"\b(?:\d{1,3}(?:,\d{3})+|\d+\.\d+|\d{3,})\b")


def _stem(w: str) -> str:
    """Light plural stemmer — good enough for token overlap, no NLP dep."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("es"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _stem_set(text: str) -> Set[str]:
    out: Set[str] = set()
    for raw in _WORD_RE.findall((text or "").lower()):
        if len(raw) < 2 or raw in _STOPWORDS:
            continue
        out.add(_stem(raw))
    return out


def extract_user_question(runtime_ctx: Dict[str, Any]) -> Optional[str]:
    """Best-effort pull of the current user question from the tool runtime_ctx.

    Mirrors agent_v2's own access: ``head_completion.prompt['content']``. Returns
    None (and the parroting check is skipped) if it isn't cheaply available.
    """
    try:
        hc = runtime_ctx.get("head_completion") if runtime_ctx else None
        prompt = getattr(hc, "prompt", None)
        if isinstance(prompt, dict):
            content = prompt.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
    except Exception:
        pass
    return None


def check_generality(
    text: str, user_question: Optional[str] = None
) -> Tuple[bool, str, str]:
    """Return ``(ok, reason, hint)``.

    ok=True  -> accept (persist the instruction).
    ok=False -> reject; ``reason`` says why, ``hint`` tells the model how to
    generalize. Conservative: only clear one-off shapes are rejected.
    """
    t = (text or "").strip()
    if not t:
        # Empty text is handled by the tool's own validation — never block here.
        return True, "", ""

    words = _WORD_RE.findall(t)

    # (b1) Too short to be a reusable rule.
    if len(words) < 6:
        return (
            False,
            "the rule is too short to be a reusable instruction",
            "State a general, reusable rule as a full sentence (what to do and when it applies), not a fragment.",
        )

    # (b2) A specific date + a numeric result reads like a single answer value.
    if _DATE_RE.search(t) and _RESULT_NUM_RE.search(t):
        return (
            False,
            "it reads like a single specific answer (a date plus a computed number) rather than a reusable rule",
            "Capture the underlying rule, definition, or method instead of a one-off computed value.",
        )

    if user_question:
        q_toks = _stem_set(user_question)
        t_toks = _stem_set(t)

        # (a) Parroting: the instruction is (almost) entirely the current question.
        if len(q_toks) >= 4 and t_toks:
            overlap = t_toks & q_toks
            coverage = len(overlap) / len(t_toks)
            jaccard = len(overlap) / len(t_toks | q_toks)
            if coverage >= 0.85 or jaccard >= 0.70:
                return (
                    False,
                    "it mostly restates the current question instead of capturing a general rule",
                    "Generalize beyond this one question — describe the reusable pattern that will apply to future, similar questions.",
                )

        # (c) "When asked X, answer Y" hard-coding of the current prompt.
        if re.match(
            r"^(when|if)\s+(asked|the user asks|someone asks|a user asks|you are asked)\b",
            t.lower(),
        ):
            q_cov = (len(_stem_set(t) & q_toks) / len(q_toks)) if q_toks else 0.0
            if q_cov >= 0.5:
                return (
                    False,
                    "it hard-codes an answer to this specific question",
                    "Write the general rule or definition the answer relies on, not a question-to-answer mapping.",
                )

    return True, "", ""
