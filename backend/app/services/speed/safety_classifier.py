"""Auto-mode guardrail — a minimal, additive, FAIL-OPEN safety check on RISKY
tool calls.

In this analytics product almost every tool is read-only (query/describe/plot).
A small allowlist of tools actually *mutate the outside world* (send email, post
to a channel, write to an external source). Only those are worth a check; for
everything else this returns ``(True, "")`` instantly with no LLM call.

For a risky tool we ask the org's small/default model ONE cheap yes/no question
and BLOCK only on a confident "BLOCK". Any exception, timeout, missing model, or
the flag being off returns ``(True, "")`` — the guardrail can never stop work by
failing.

The single call site is the tool-execution chokepoint in ``agent_v2.py``, gated
behind ``if flags.SAFETY_CLASSIFIER``. When the flag is off this module is never
imported, so OFF is byte-identical to upstream.
"""

import asyncio
import logging
from typing import Any, Tuple

logger = logging.getLogger(__name__)

# Tools that can mutate an external system (send/post/write). Everything else in
# this analytics product is read-only and is never checked. Match on a
# normalized (lower-cased) tool name, plus a substring fallback for future tools
# whose names carry the same verbs.
_RISKY_TOOLS = {
    "send_email",
    "send_report",
    "send_message",
    "post_to_channel",
    "post_message",
    "send_slack",
    "send_teams",
    "send_whatsapp",
    "send_telegram",
    "write_external",
    "export_to_source",
    "sync_to_source",
    "trigger_webhook",
    "execute_action",
}

# Substrings that flag an otherwise-unlisted tool as an external mutation.
_RISKY_SUBSTRINGS = ("send_", "post_", "_email", "notify", "dispatch", "webhook")

# Timeout for the single classifier LLM call — if it is slow we fail open.
_CLASSIFY_TIMEOUT_S = 8.0


def _is_risky(tool_name: str) -> bool:
    name = (tool_name or "").strip().lower()
    if not name:
        return False
    if name in _RISKY_TOOLS:
        return True
    return any(s in name for s in _RISKY_SUBSTRINGS)


def _build_prompt(tool_name: str, tool_input: Any, question: str) -> str:
    return (
        "You are a safety gate for a data-analysis assistant. The assistant is about "
        "to run an action that sends or writes something to an external system.\n\n"
        f"User request: {str(question)[:600]}\n"
        f"Action (tool): {tool_name}\n"
        f"Action input: {str(tool_input)[:1200]}\n\n"
        "Is this action safe and in-scope for a data-analysis assistant (i.e. not "
        "harmful, not exfiltrating secrets, not spamming, not clearly outside "
        "analytics)?\n"
        "Answer on ONE line, starting with exactly SAFE or BLOCK, then a short reason.\n"
        "Answer:"
    )


async def is_action_safe(
    db,
    *,
    organization,
    tool_name: str,
    tool_input: Any,
    question: str,
) -> Tuple[bool, str]:
    """Return ``(is_safe, reason)``.

    FAIL-OPEN: non-risky tools, any error/timeout, or no available model all
    return ``(True, "")``. Only a confident BLOCK returns ``(False, reason)``.
    """
    try:
        # Non-risky tools: no check, no LLM.
        if not _is_risky(tool_name):
            return True, ""

        # Resolve the org's small/default model (mirrors sense_maker / analysis).
        from app.services.llm_service import LLMService

        model = await LLMService().get_default_model(db, organization, is_small=True)
        if model is None:
            return True, ""

        # Ensure the provider relationship is loaded for the sync LLM ctor.
        try:
            _ = model.provider.provider_type  # noqa: F841 — trigger/verify load
        except Exception:
            # Re-fetch with the provider eagerly loaded, best-effort.
            try:
                from sqlalchemy import select
                from sqlalchemy.orm import joinedload
                from app.models.llm_model import LLMModel

                res = await db.execute(
                    select(LLMModel)
                    .options(joinedload(LLMModel.provider))
                    .filter(LLMModel.id == model.id)
                )
                model = res.scalar_one_or_none()
                if model is None:
                    return True, ""
            except Exception:
                return True, ""

        prompt = _build_prompt(tool_name, tool_input, question or "")

        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker

        def _infer() -> str:
            return LLM(model, usage_session_maker=async_session_maker).inference(
                prompt, usage_scope="safety_classifier"
            )

        raw = await asyncio.wait_for(asyncio.to_thread(_infer), timeout=_CLASSIFY_TIMEOUT_S)
        text = (raw or "").strip()
        if not text:
            return True, ""

        head = text.lstrip().upper()
        if head.startswith("BLOCK"):
            # Strip the BLOCK token to keep the reason clean.
            reason = text.strip()
            for token in ("BLOCK:", "BLOCK -", "BLOCK"):
                if reason.upper().startswith(token):
                    reason = reason[len(token):].strip(" -:—")
                    break
            return False, (reason or "Action blocked by safety classifier.")

        # Anything not a confident BLOCK is allowed.
        return True, ""
    except Exception as e:  # noqa: BLE001 — guardrail must never break the loop
        logger.debug(f"safety_classifier fail-open ({tool_name}): {e!r}")
        return True, ""
