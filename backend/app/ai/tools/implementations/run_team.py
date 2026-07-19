"""run_team Tool — spin up a TEAM of specialist sub-agents in parallel.

An orchestrator tool: the calling model proposes a team of role specialists
(Data / Analysis / Chart / Doc / Deck), and this tool spawns them concurrently
via ``run_team_fanout``, each scoped to its department's skills and each in its
own runtime_ctx copy with ``subagent_depth`` incremented. Per-sub-agent
lifecycle changes are emitted live as ToolProgress events carrying a distinct
``title`` per role, so the FE "Sub-agents" panel shows each specialist.

Self-gates on ``flags.SUBAGENT_TEAM``: when the team feature is off the tool
returns a ToolError ("team disabled") and does NO work (fresh deploy behaves
like upstream). Re-entrancy: a sub-agent (``subagent_depth`` >= 1) may NOT spawn
a nested team.

Native ToolRegistry pattern (auto-registered via implementations/). Mirrors
``delegate_subtask.py`` structure.
"""
from typing import AsyncIterator, Dict, Any, Type
import asyncio
import logging

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolProgressEvent,
    ToolEndEvent,
    ToolErrorEvent,
)
from app.ai.tools.schemas.run_team import RunTeamInput, RunTeamOutput
from app.ai.runner.orchestrator import run_team_fanout
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

_STATUS_TITLE = {
    "spawned": "spawned",
    "running": "working…",
    "done": "done",
    "error": "error",
}


class RunTeamTool(Tool):
    """Spin up a team of specialist sub-agents to handle a multi-part request."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="run_team",
            description=(
                "Spin up a team of specialist sub-agents (data, analysis, chart, "
                "doc, deck) to handle a multi-part request in parallel; use for "
                "report+deck, dashboard+excel, or diagnose+deliver tasks."
            ),
            category="both",
            version="1.0.0",
            input_schema=RunTeamInput.model_json_schema(),
            output_schema=RunTeamOutput.model_json_schema(),
            max_retries=0,
            timeout_seconds=300,
            idempotent=False,
            tags=["subagent", "team", "orchestrator"],
            examples=[
                {
                    "input": {
                        "roles": [
                            {
                                "key": "data",
                                "name": "Data Agent",
                                "department": "Analytics",
                                "task": "Pull Q3 revenue by region and by product line.",
                            },
                            {
                                "key": "analysis",
                                "name": "Finance Analyst",
                                "department": "Finance",
                                "task": "Explain the drivers of the Q3 revenue movement.",
                                "depends_on": ["data"],
                            },
                            {
                                "key": "deck",
                                "name": "Deck Agent",
                                "department": "Documents",
                                "task": "Summarize the findings into a 5-slide outline.",
                                "depends_on": ["analysis"],
                            },
                        ]
                    },
                    "description": "Report + deck: data → analysis → deck, run as a team.",
                }
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return RunTeamInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return RunTeamOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        try:
            data = RunTeamInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        # Self-gate: team feature off -> refuse, no work.
        if not flags.SUBAGENT_TEAM:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": "team disabled", "code": "TEAM_DISABLED"},
            )
            return

        # Re-entrancy: a sub-agent must never spawn a nested team.
        depth = 0
        try:
            depth = int((runtime_ctx or {}).get("subagent_depth", 0) or 0)
        except Exception:
            depth = 0
        if depth >= 1:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": "no nested teams", "code": "NO_NESTED_TEAM"},
            )
            return

        roles = [r.model_dump() for r in data.roles]
        yield ToolStartEvent(
            type="tool.start",
            payload={
                "team_size": len(roles),
                "roles": [{"key": r.get("key"), "name": r.get("name")} for r in roles],
            },
        )

        # Live per-sub-agent progress: run_team_fanout fires a sync on_event
        # callback; we bridge it into this async generator via a queue so each
        # lifecycle change is yielded as a distinct-titled ToolProgress. The FE
        # Sub-agents panel keys off the per-role `title` + subagent identity.
        queue: asyncio.Queue = asyncio.Queue()
        role_name = {r.get("key"): r.get("name") for r in roles}
        role_dept = {r.get("key"): r.get("department") for r in roles}

        def _on_event(role_key: str, status: str, detail: str = "") -> None:
            try:
                queue.put_nowait((role_key, status, detail))
            except Exception:
                pass

        task = asyncio.create_task(
            run_team_fanout(
                runtime_ctx=runtime_ctx, roles=roles, on_event=_on_event
            )
        )

        try:
            while not task.done() or not queue.empty():
                try:
                    role_key, status, detail = await asyncio.wait_for(
                        queue.get(), timeout=0.25
                    )
                except asyncio.TimeoutError:
                    continue
                name = role_name.get(role_key) or role_key
                title = f"{name} · {_STATUS_TITLE.get(status, status)}"
                yield ToolProgressEvent(
                    type="tool.progress",
                    payload={
                        # A distinct sub-agent title per role so the FE renders
                        # each specialist as its own lane.
                        "title": title,
                        "subagent": True,
                        "subagent_key": role_key,
                        "role": name,
                        "department": role_dept.get(role_key),
                        "status": status,
                        "detail": detail,
                    },
                )
            result = await task
        except Exception as e:
            logger.exception("run_team failed: %s", e)
            # Make sure the fan-out task is awaited/cancelled cleanly.
            try:
                if not task.done():
                    result = await task
                else:
                    result = task.result()
            except Exception:
                result = {"roles": [], "merged_summary": ""}
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Team run failed: {e}", "code": "TEAM_FAILED"},
            )
            return

        result = result or {}
        role_recs = result.get("roles", []) or []
        merged = result.get("merged_summary", "") or ""
        done = sum(1 for r in role_recs if r.get("status") == "done")
        errored = sum(1 for r in role_recs if r.get("status") == "error")

        output = RunTeamOutput(
            success=True,
            merged_summary=merged,
            roles=role_recs,
            message=f"{done} done, {errored} error(s) of {len(role_recs)} sub-agents",
        )
        yield ToolEndEvent(
            type="tool.end",
            payload={
                "output": output.model_dump(),
                "observation": {"summary": merged[:300]},
            },
        )
