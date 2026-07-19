"""Per-run token budget (loop-engineering termination guardrail).

A cumulative estimated-token counter for a single team/department fan-out run.
Iteration caps already exist elsewhere; this adds the missing *cost* cap so a
runaway team can't quietly burn the org's OpenRouter budget.

Design: a ``ContextVar`` holds ONE mutable dict ``{"max": int, "used": int,
"stopped": bool}``. ``start_run_budget`` sets it once at the top of the run.
Child ``asyncio.gather`` tasks and ``asyncio.to_thread`` threads inherit a COPY
of the context that still references the SAME dict object, so in-place mutation
(``d["used"] += n``) is visible everywhere — accumulation works across the
parallel roles and the off-thread ``LLM.inference`` call.

Tokens are *estimated* (chars/4) at the single LLM chokepoint (``_llm_infer``);
we do not have precise per-call usage there, and the task explicitly allows the
chars/4 heuristic when precise usage isn't cleanly observable at one chokepoint.

Everything here is fail-soft: any error is swallowed and treated as "no budget
active" so a broken budget can never break a run.
"""
from __future__ import annotations

import contextvars
import os
from typing import Optional

_BUDGET: "contextvars.ContextVar[Optional[dict]]" = contextvars.ContextVar(
    "run_budget", default=None
)

# Default cap; overridable per-run (runtime_ctx) or via env.
_DEFAULT_BUDGET_TOKENS = 150000


def _env_default() -> int:
    try:
        v = int(os.environ.get("HYBRID_RUN_BUDGET_TOKENS", "") or _DEFAULT_BUDGET_TOKENS)
        return v if v > 0 else _DEFAULT_BUDGET_TOKENS
    except Exception:
        return _DEFAULT_BUDGET_TOKENS


def start_run_budget(max_tokens: Optional[int] = None) -> dict:
    """Begin a per-run budget. Returns the live (mutable) budget dict.

    ``max_tokens`` None/<=0 -> the env/default cap. Never raises.
    """
    try:
        cap = int(max_tokens) if max_tokens else 0
    except Exception:
        cap = 0
    if cap <= 0:
        cap = _env_default()
    budget = {"max": cap, "used": 0, "stopped": False}
    try:
        _BUDGET.set(budget)
    except Exception:
        pass
    return budget


def _estimate_tokens(prompt: str, response: str) -> int:
    """Coarse chars/4 token estimate for one LLM call. Never raises."""
    try:
        pl = len(prompt) if isinstance(prompt, str) else 0
        rl = len(response) if isinstance(response, str) else 0
        return (pl + rl) // 4
    except Exception:
        return 0


def add_usage(prompt: str = "", response: str = "") -> None:
    """Add one LLM call's estimated tokens to the active run budget (in place).

    No-op when no budget is active. Never raises.
    """
    try:
        budget = _BUDGET.get()
        if not budget:
            return
        budget["used"] = int(budget.get("used", 0) or 0) + _estimate_tokens(prompt, response)
    except Exception:
        pass


def is_exhausted() -> bool:
    """True when a budget is active AND its used estimate has reached the cap.

    False when no budget is active (fail-open). Never raises.
    """
    try:
        budget = _BUDGET.get()
        if not budget:
            return False
        exhausted = int(budget.get("used", 0) or 0) >= int(budget.get("max", 0) or 0)
        if exhausted:
            budget["stopped"] = True
        return exhausted
    except Exception:
        return False


def snapshot() -> Optional[dict]:
    """Return a copy of the active budget dict, or None. Never raises."""
    try:
        budget = _BUDGET.get()
        return dict(budget) if budget else None
    except Exception:
        return None
