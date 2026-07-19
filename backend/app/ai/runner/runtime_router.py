"""Deterministic autonomy classifier (P7 — Track C "leash").

Picks how tight the approval leash on a Work task should be so a non-technical
user isn't forced to understand approval modes. Pure keyword heuristic, no LLM,
fail-soft.

Contract (mirrors lane_router):
  * NEVER imports or gates on ``hybrid_flags`` — the caller owns the gate.
  * NEVER raises. Any error → "manual" (the safest, tightest leash).
  * Pure function of its arguments.

Policy: default to "manual" (tightest). RELAX to "auto" only for a task that
reads like pure read-only analysis AND carries no risky / outward / destructive
signal. It NEVER returns "skip" — auto-removing the approval gate entirely is
too dangerous to infer from a prompt.
"""
from __future__ import annotations

# Any of these = keep the manual gate. Writes, outward sends, destructive or
# operational actions — never auto-relaxed.
_RISKY_TOKENS = frozenset({
    "delete", "drop", "truncate", "remove", "purge", "wipe",
    "update", "insert", "write", "overwrite", "modify", "alter", "edit",
    "send", "email", "mail", "notify", "message", "post", "publish", "share",
    "deploy", "release", "execute", "run", "trigger", "schedule",
    "pay", "transfer", "invoice", "refund", "charge", "order", "buy",
    "grant", "revoke", "provision", "migrate", "sync", "upload", "commit",
})

# Positive read-only signal. At least one of these must be present to relax.
_READONLY_TOKENS = frozenset({
    "analyze", "analyse", "analysis", "report", "summary", "summarize",
    "summarise", "chart", "graph", "dashboard", "visualize", "visualise",
    "trend", "compare", "comparison", "breakdown", "insight", "insights",
    "explain", "describe", "show", "list", "count", "explore", "review",
    "forecast", "profile", "overview", "rank", "top", "distribution",
})


def classify_autonomy(*, prompt: str) -> str:
    """Return "auto" for clearly read-only analysis, else "manual". Never raises."""
    try:
        text = (prompt or "").lower()
        if not text:
            return "manual"
        tokens = set(
            "".join(c if c.isalnum() else " " for c in text).split()
        )
        if tokens & _RISKY_TOKENS:
            return "manual"
        if tokens & _READONLY_TOKENS:
            return "auto"
        return "manual"
    except Exception:
        return "manual"
