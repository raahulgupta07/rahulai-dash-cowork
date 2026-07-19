"""Per-user memory tool — `update_user_memory` (upstream #703).

A native auto-registered Tool that lets the agent maintain durable facts about
the CURRENT user across sessions (writing style, preferences, recurring
context) via the vectorless agent_memory store at scope='user' (own data,
auto-approved). Distinct from `remember`/`recall`: this is the user's profile,
not the analyst's project scratchpad, and it's the same store the profile
"Instructions & Memory" tab reads/writes.

Self-gates on ``flags.USER_MEMORY``: when OFF it returns a benign no-op result
(success=True, status='disabled') so a fresh deploy behaves like upstream — no
DB hit, no leak. Never raise into the loop.
"""
from typing import AsyncIterator, Dict, Any, Type
import logging

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
)
from app.ai.tools.schemas.agent_memory import (
    UpdateUserMemoryInput,
    UpdateUserMemoryOutput,
)
from app.settings.hybrid_flags import flags
from app.ai.brain import agent_memory

logger = logging.getLogger(__name__)


class UpdateUserMemoryTool(Tool):
    """Save/replace/delete a durable fact about the current user."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="update_user_memory",
            description=(
                "Remember a durable fact/preference about the CURRENT user for "
                "future conversations (e.g. writing style, preferred currency/"
                "units, recurring goals, role/team context). Use action='upsert' "
                "with text (pass id to replace an existing fact) or "
                "action='delete' with id. Store lasting preferences only — never "
                "secrets or credentials, and consolidate rather than accumulate "
                "near-duplicates."
            ),
            category="both",
            version="1.0.0",
            input_schema=UpdateUserMemoryInput.model_json_schema(),
            output_schema=UpdateUserMemoryOutput.model_json_schema(),
            max_retries=1,
            timeout_seconds=15,
            idempotent=False,
            tags=["memory", "user", "preferences"],
            examples=[
                {
                    "input": {"action": "upsert", "text": "Prefers concise, bulleted answers.",
                              "mem_key": "writing_style"},
                    "description": "Remember a writing-style preference for this user",
                },
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return UpdateUserMemoryInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return UpdateUserMemoryOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        try:
            data = UpdateUserMemoryInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        action = (data.action or "upsert").strip().lower()
        yield ToolStartEvent(
            type="tool.start",
            payload={"action": action, "mem_key": data.mem_key},
        )

        # Gate: behave as a no-op when the feature is off (no leak, no DB hit).
        if not flags.USER_MEMORY:
            output = UpdateUserMemoryOutput(
                success=True,
                status="disabled",
                message="User memory is not enabled.",
            )
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {"summary": "User memory disabled; nothing changed."},
                },
            )
            return

        db = runtime_ctx.get("db")
        organization = runtime_ctx.get("organization")
        user = runtime_ctx.get("user") or runtime_ctx.get("current_user")
        if not db or not organization or not user:
            # No signed-in user -> nothing to scope to. Benign no-op (not an error).
            output = UpdateUserMemoryOutput(
                success=True,
                status="failed",
                message="No signed-in user context; nothing saved.",
            )
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {"summary": "No user context; user memory unchanged."},
                },
            )
            return

        try:
            if action == "delete":
                ok = await agent_memory.delete_user_memory(
                    db, organization=organization, user=user, mem_id=(data.id or "")
                )
                output = UpdateUserMemoryOutput(
                    success=True,
                    status="deleted" if ok else "failed",
                    id=(data.id if ok else None),
                    message="Removed from your memory." if ok
                    else "Could not find that memory to delete.",
                )
            else:
                res = await agent_memory.write_user_memory(
                    db,
                    organization=organization,
                    user=user,
                    text=(data.text or ""),
                    mem_key=data.mem_key,
                    replace_id=data.id,
                )
                output = UpdateUserMemoryOutput(
                    success=bool(res.get("success", False)),
                    status=str(res.get("status") or ""),
                    id=res.get("id"),
                    message=str(res.get("message") or ""),
                )
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {"summary": output.message},
                },
            )
        except Exception as e:
            logger.exception(f"update_user_memory failed: {e}")
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"update_user_memory failed: {e}",
                         "code": "USER_MEMORY_FAILED"},
            )
