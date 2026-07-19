"""Continuous-training capture hook (HYBRID_CONTINUOUS_TRAINING, default OFF).

When a NORMAL chat turn answers SUCCESSFULLY, capture what was learned from that
turn as PENDING (approval-gated) knowledge — mirroring the 👎 self-learning path
but firing on every good answer instead of on a thumbs-down. This lets the agent
keep improving from real usage without a training run.

Everything here REUSES existing brain modules — no new persistence, no new gate:
  * ``ai.brain.distiller.gather_feedback_context`` resolves the Q + A of the turn.
  * ``ai.brain.knowledge_proposer.propose_knowledge_from_completion`` UPSERTs
    ``status='pending'`` SemanticTable + MetricDefinition proposals (never
    overwrites approved rows), stamping its own evidence.
The golden-query capture already runs at create_data level
(``query_learning.capture_live_run``) so it is NOT duplicated here.

Contract (mirrors :mod:`app.services.auto_artifact`):
  * Flag-gated — OFF ⇒ this module is a no-op (byte-identical to today).
  * Background — fire-and-forget ``asyncio.create_task`` with a STRONG ref
    (``_BG_TASKS``) so the task isn't garbage-collected mid-run (asyncio holds
    only a weak ref). Fresh detached DB session; org/user/completion/report are
    reloaded BY PK inside that session (never reuse the request session's
    expired ORM objects).
  * Fail-soft — every error is swallowed + logged; it NEVER raises into the chat
    response or the SSE stream.
  * Skips ``mode == 'training'`` reports (that path already captures a pending
    training build — avoid double-capture) and non-successful turns.
"""
from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)

# Strong references to in-flight background captures. asyncio.create_task holds
# only a WEAK ref, so a fire-and-forget task can be collected mid-run (here,
# during the LLM call); keep it alive here and drop it on completion.
_BG_TASKS: "set[asyncio.Task]" = set()


async def _run_continuous_capture(
    *,
    completion_id: str,
    report_id: str,
    organization_id: str,
    user_id: str,
    model=None,
) -> None:
    """Detached-session worker: gate, resolve the turn, propose pending knowledge.

    Self-contained; never raises (each reused helper also degrades to a no-op).
    """
    try:
        from app.settings.hybrid_flags import flags

        if not flags.CONTINUOUS_TRAINING:
            return

        from app.settings.database import create_async_session_factory

        async_session = create_async_session_factory()
        async with async_session() as session:
            # Reload everything BY PK in this fresh session (request-session ORM
            # objects are detached/expired here).
            from app.models.organization import Organization
            from app.models.user import User
            from app.models.report import Report
            from app.models.completion import Completion

            report = await session.get(Report, report_id)
            organization = await session.get(Organization, organization_id)
            user = await session.get(User, user_id) if user_id else None
            completion = await session.get(Completion, completion_id)
            if organization is None or completion is None or report is None:
                return
            if getattr(report, "organization_id", None) != organization_id:
                return

            # Skip reports already in 'training' mode — that path captures a
            # pending training build; capturing here too would double up.
            if str(getattr(report, "mode", "") or "") == "training":
                return

            # Only act on a SUCCESSFUL answer turn (no error, not stopped).
            if str(getattr(completion, "status", "") or "") != "success":
                return
            if getattr(completion, "sigkill", None) is not None:
                return

            # Resolve the Q + A of this turn (reuses the distiller helper). If we
            # can't recover both sides, there's nothing to learn from.
            from app.ai.brain.distiller import gather_feedback_context

            ctx = await gather_feedback_context(session, completion)
            if not ctx.get("question") or not ctx.get("bad_answer"):
                return

            # Propose pending knowledge from the turn. Gate on the SAME capability
            # check ``_run_propose_knowledge`` uses; the proposer itself also
            # re-checks DISTILLER + these flags and self-gates.
            if not (flags.SEMANTIC_LAYER or flags.METRICS_CATALOG):
                return

            # Resolve the org's small model. A model passed from the request
            # scope is DETACHED here — LLM(model) lazy-loads model.provider →
            # greenlet crash — so reload it BY PK into THIS session; on any miss
            # fall back to resolving the org default fresh (mirrors
            # _run_propose_knowledge).
            small_model = None
            if model is not None:
                try:
                    small_model = await session.get(type(model), getattr(model, "id", None))
                except Exception:
                    small_model = None
            if small_model is None:
                from app.services.llm_service import LLMService
                small_model = await LLMService().get_default_model(
                    session, organization, user, is_small=True
                )

            from app.ai.brain.knowledge_proposer import propose_knowledge_from_completion

            await propose_knowledge_from_completion(
                session,
                organization=organization,
                user=user,
                completion=completion,
                model=small_model,
            )
            logger.info(
                "continuous-training: captured pending knowledge for completion %s",
                completion_id,
            )
    except Exception:  # noqa: BLE001 — never affect the chat response/stream
        logger.warning(
            "continuous-training capture skipped for completion %s",
            completion_id,
            exc_info=True,
        )


def schedule_continuous_capture(
    *,
    completion_id: str,
    report_id: str,
    organization_id: str,
    user_id: str,
    model=None,
) -> None:
    """Schedule a background continuous-training capture for a just-finished turn.

    Flag-gated, fail-soft. NEVER raises into the caller — safe to call from either
    completion path right after the run (answer + sense_making) has succeeded.
    All ids are passed as STRINGS; the worker reloads everything by PK.
    """
    try:
        from app.settings.hybrid_flags import flags

        if not flags.CONTINUOUS_TRAINING:
            return
        task = asyncio.create_task(
            _run_continuous_capture(
                completion_id=str(completion_id),
                report_id=str(report_id),
                organization_id=str(organization_id),
                user_id=str(user_id),
                model=model,
            )
        )
        _BG_TASKS.add(task)
        task.add_done_callback(_BG_TASKS.discard)
    except Exception:  # noqa: BLE001 — scheduling must never break the response
        logger.warning("continuous-training scheduling skipped", exc_info=True)
