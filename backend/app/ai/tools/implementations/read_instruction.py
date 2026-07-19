"""Read Instruction Tool - fetch ONE instruction's full text by id (upstream #697).

Companion to the compact instruction CATALOG block: when the instruction set for a
report exceeds injection capacity, over-capacity instructions are injected as ONE
catalog line each (id + title) instead of silently vanishing. The planner pulls any
that look relevant into full context with this tool.

Self-gates on ``flags.INSTR_CATALOG``: when OFF it returns a benign empty result
(success=True, no text) and is also hidden from the planner catalog by the registry,
so a fresh deploy behaves exactly like upstream. Org-scoped + fail-soft; never raises
into the loop.
"""

from typing import AsyncIterator, Dict, Any, Type
from pydantic import BaseModel
import logging

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas.read_instruction import (
    ReadInstructionInput,
    ReadInstructionOutput,
)
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
)

logger = logging.getLogger(__name__)


class ReadInstructionTool(Tool):
    """Fetch the full text of one instruction by id (from the CATALOG block)."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="read_instruction",
            description=(
                "RESEARCH: Fetch the FULL text of one instruction by its id. Use this "
                "to pull an entry from the CATALOG block (the 'use read_instruction to "
                "fetch' list of id + title) into full context when it looks relevant to "
                "the current question. Pass the exact instruction id from the catalog line."
            ),
            category="both",
            version="1.0.0",
            input_schema=ReadInstructionInput.model_json_schema(),
            output_schema=ReadInstructionOutput.model_json_schema(),
            max_retries=1,
            timeout_seconds=15,
            idempotent=True,
            required_permissions=[],
            tags=["instruction", "catalog", "knowledge"],
            examples=[
                {
                    "input": {"instruction_id": "be8090a2-1234-4c56-89ab-000000000000"},
                    "description": "Fetch the full text of a catalog instruction by id.",
                }
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return ReadInstructionInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return ReadInstructionOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        # Self-gate: benign no-op when the feature flag is off (defense in depth;
        # the registry also hides this tool from the planner catalog when off).
        try:
            from app.settings.hybrid_flags import flags
            enabled = bool(flags.INSTR_CATALOG)
        except Exception:
            enabled = False

        if not enabled:
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": ReadInstructionOutput(
                        success=True,
                        message="read_instruction is disabled (INSTR_CATALOG off).",
                    ).model_dump(),
                    "observation": {"summary": "read_instruction disabled", "artifacts": []},
                },
            )
            return

        try:
            data = ReadInstructionInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        yield ToolStartEvent(
            type="tool.start",
            payload={"instruction_id": data.instruction_id},
        )

        db = runtime_ctx.get("db")
        organization = runtime_ctx.get("organization")
        if not all([db, organization]):
            yield ToolErrorEvent(
                type="tool.error",
                payload={
                    "error": "Missing required runtime context (db, organization)",
                    "code": "MISSING_CONTEXT",
                },
            )
            return

        try:
            from sqlalchemy import select, and_
            from app.models.instruction import Instruction

            # Org-scoped fetch: an instruction is only readable within its own org.
            stmt = select(Instruction).where(
                and_(
                    Instruction.id == data.instruction_id,
                    Instruction.organization_id == str(organization.id),
                    Instruction.deleted_at.is_(None),
                )
            )
            result = await db.execute(stmt)
            inst = result.scalar_one_or_none()

            if inst is None:
                yield ToolEndEvent(
                    type="tool.end",
                    payload={
                        "output": ReadInstructionOutput(
                            success=False,
                            id=data.instruction_id,
                            message="Instruction not found in this organization.",
                        ).model_dump(),
                        "observation": {
                            "summary": f"Instruction {data.instruction_id} not found",
                            "artifacts": [],
                        },
                    },
                )
                return

            output = ReadInstructionOutput(
                success=True,
                id=str(inst.id),
                title=getattr(inst, "title", None),
                text=getattr(inst, "text", "") or "",
                category=getattr(inst, "category", None),
                message="ok",
            )

            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {
                        "summary": f"Read instruction {output.id}: {output.title or ''}".strip(),
                        "artifacts": [
                            {
                                "type": "instruction",
                                "id": output.id,
                                "title": output.title,
                                "category": output.category,
                            }
                        ],
                    },
                },
            )
        except Exception as e:
            logger.exception(f"read_instruction failed: {e}")
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Read failed: {e}", "code": "READ_FAILED"},
            )
