"""Cowork approval gate (hybrid HYBRID_COWORK).

A small, side-effect-free policy layer that decides — given a report's
``approval_mode`` and a description of the action the agent is about to take —
whether to pause for the human, and resolves the pause by reusing the existing
cross-worker confirmation registry (``confirmation.py``).

Two dimensions, kept separate:
  * approval_mode: 'manual' | 'auto' | 'skip'   (the user's dial)
  * the action:    outward? unsafe?             (properties of what's about to run)

Decision matrix (only consulted when mode == 'cowork'):

    approval_mode   analysis/query/build   sensitive tool   outward OR unsafe
    -----------     --------------------   --------------   -----------------
    manual          run                    PAUSE            PAUSE
    auto            run                    run              PAUSE
    skip            run                    run              run

Outward = anything that leaves the workspace (send email, push to a connector,
external write, publish/share). Unsafe = destructive/irreversible (delete,
overwrite, drop). These are ALWAYS gated in manual/auto regardless of skill.

Analysis/query/build = read a source, run a query, build a chart/deck/dashboard,
dispatch a sub-agent team. The leash is about OUTWARD actions, not about pausing
before every internal step, so these run in manual too. Sensitive tools
(_MANUAL_GATE_TOOLS: write to your live docs, call an external MCP, fetch the web,
schedule recurring runs) pause under MANUAL only — that's what makes manual a
tighter leash than auto without freezing on plain analysis.

Nothing here imports the agent; callers (Phase 4 wiring) pass in the action
descriptor and a coroutine that surfaces the approval request to the UI.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional

logger = logging.getLogger(__name__)

# Long enough that a human has time to respond; short enough that an abandoned
# run doesn't hang a worker forever. Fail-closed on timeout (see gate()).
DEFAULT_APPROVAL_TIMEOUT_S = 15 * 60

VALID_MODES = ("manual", "auto", "skip")

# Tool/action names that always count as leaving the workspace. Extend as new
# egress tools land. Matching is substring-insensitive so 'send_email',
# 'outlook_send', 'connector_push_powerbi' all trip it.
_OUTWARD_MARKERS = (
    "send", "email", "publish", "share", "push", "post", "upload",
    "connector_write", "external_write", "notify", "dispatch_email",
)
# Destructive / irreversible.
_UNSAFE_MARKERS = ("delete", "drop", "truncate", "overwrite", "purge", "remove")

# Denylist of genuinely sensitive tools that DON'T match the outward/unsafe
# name markers but still deserve a look under the tightest leash: they write into
# the user's own documents, call arbitrary external tools, hit the network, or
# commit recurring automation. Pure analysis / query / build / team tools are NOT
# here, so they run without a gate. These pause in MANUAL only (auto trusts them);
# truly outward (send/publish) + unsafe (delete/drop) are handled by the markers
# above and gate in BOTH manual and auto.
_MANUAL_GATE_TOOLS = frozenset({
    "write_to_excel", "write_officejs_code", "execute_mcp", "web_fetch",
    "create_scheduled_task", "cancel_scheduled_task",
})


def _matches(name: str, markers) -> bool:
    n = (name or "").lower()
    return any(m in n for m in markers)


@dataclass(frozen=True)
class ActionDescriptor:
    """What the agent is about to do."""
    name: str
    is_outward: Optional[bool] = None   # None → infer from name
    is_unsafe: Optional[bool] = None    # None → infer from name
    summary: str = ""                   # human-facing one-liner for the prompt

    @property
    def outward(self) -> bool:
        return self.is_outward if self.is_outward is not None else _matches(self.name, _OUTWARD_MARKERS)

    @property
    def unsafe(self) -> bool:
        return self.is_unsafe if self.is_unsafe is not None else _matches(self.name, _UNSAFE_MARKERS)


def requires_approval(approval_mode: str, action: ActionDescriptor) -> bool:
    """Pure decision: does this action need a human OK under this mode?

    Order matters:
      1. skip                       → never pause.
      2. outward OR unsafe          → ALWAYS pause (both manual and auto). The
                                      leash exists for exactly these (send/publish,
                                      delete/drop).
      3. manual + sensitive tool    → pause (writes to your docs, external calls,
                                      network, recurring automation — _MANUAL_GATE_TOOLS).
      4. otherwise                  → run. Pure analysis / query / build / team
                                      tools flow in manual and auto both.
    """
    mode = (approval_mode or "manual").lower()
    if mode == "skip":
        return False
    if action.outward or action.unsafe:
        return True
    if mode == "manual" and (action.name or "").lower() in _MANUAL_GATE_TOOLS:
        return True
    return False


@dataclass(frozen=True)
class GateResult:
    approved: bool
    paused: bool          # did we actually surface a prompt?
    timed_out: bool = False
    reason: str = ""
    always: bool = False  # user checked "always allow this tool for this run"


async def gate(
    approval_mode: str,
    action: ActionDescriptor,
    *,
    surface_request: Optional[Callable[[str, ActionDescriptor], Awaitable[None]]] = None,
    timeout_s: int = DEFAULT_APPROVAL_TIMEOUT_S,
) -> GateResult:
    """Evaluate the gate for one action.

    If no approval is required → GateResult(approved=True, paused=False).
    Otherwise: emit the approval request via ``surface_request`` (which shows the
    Allow/Deny card in the UI), then block on the confirmation registry until the
    user answers. Fail-closed: on timeout the action is NOT approved.
    """
    if not requires_approval(approval_mode, action):
        return GateResult(approved=True, paused=False, reason="no approval required")

    confirmation_id = str(uuid.uuid4())
    logger.info(
        "approval_gate: pausing for %r (mode=%s, outward=%s, unsafe=%s, id=%s)",
        action.name, approval_mode, action.outward, action.unsafe, confirmation_id,
    )

    if surface_request is not None:
        try:
            await surface_request(confirmation_id, action)
        except Exception as e:  # noqa: BLE001 — surfacing must never crash the run
            logger.warning("approval_gate: surface_request failed: %s", e)

    # Reuse the hardened cross-worker registry, but never auto-approve.
    from app.ai.tools.confirmation import wait_for_confirmation
    resp = await wait_for_confirmation(
        confirmation_id, timeout=timeout_s, auto_approve_on_timeout=False
    )
    approved = bool(resp.get("approved"))
    timed_out = bool(resp.get("timed_out"))
    return GateResult(
        approved=approved,
        paused=True,
        timed_out=timed_out,
        reason=("timed out — fail-closed" if timed_out else ("approved" if approved else "denied")),
        always=bool(resp.get("always")) and approved,
    )


# ── Phase 3: per-report "always allow this tool" allow-set ──────────────────
# A small, additive read/write layer on top of `report.config`. Does NOT touch
# `requires_approval`/`gate()` above — callers (agent_v2.py) check
# `is_always_allowed` BEFORE invoking `gate()`, and call `remember_always_allow`
# AFTER a resolved GateResult comes back with `always=True`.

def _allow_list(report) -> list:
    try:
        cfg = getattr(report, "config", None) or {}
        if not isinstance(cfg, dict):
            return []
        tools = cfg.get("approval_allow_tools") or []
        return [t for t in tools if isinstance(t, str)]
    except Exception:  # noqa: BLE001 — a broken read must never block a tool run
        return []


def is_always_allowed(report, tool_name: str) -> bool:
    """True if this report's allow-set already covers `tool_name` (case-sensitive,
    exact match on the tool name passed to `gate()`)."""
    if report is None or not tool_name:
        return False
    return tool_name in _allow_list(report)


def remember_always_allow(report, tool_name: str) -> bool:
    """Append `tool_name` to the report's allow-set (idempotent). Mutates
    `report.config` in place; the caller is responsible for `flag_modified` +
    commit (it already holds the db session). Returns True if the set changed."""
    if report is None or not tool_name:
        return False
    try:
        cfg = dict(getattr(report, "config", None) or {})
        tools = list(cfg.get("approval_allow_tools") or [])
        if tool_name in tools:
            return False
        tools.append(tool_name)
        cfg["approval_allow_tools"] = tools
        report.config = cfg
        return True
    except Exception as e:  # noqa: BLE001 — never break the run over bookkeeping
        logger.warning("approval_gate: remember_always_allow failed: %s", e)
        return False
