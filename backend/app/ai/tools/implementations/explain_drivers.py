"""explain_drivers Tool — driver attribution for a measure's change.

Explore → Explain (E). Given a measure and two time windows, decompose the
measure's CHANGE by dimension into ranked movers + a one-line business
implication. Numbers come from SQL; only the implication is a single cheap LLM
call. Shares ONE service function with the dashboard's Explain route
(``services/explore/explain.explain_drivers``) — no duplicate logic.

Self-gates on ``flags.EXPLAIN_DRIVERS``: when off the tool returns a no-op
(success, empty payload) and never raises. Native ToolRegistry pattern
(auto-registered via implementations/).
"""
from typing import Any, AsyncIterator, Dict, Type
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
from app.ai.tools.schemas.explain_drivers import (
    ExplainDriversInput,
    ExplainDriversOutput,
)
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)


class ExplainDriversTool(Tool):
    """Decompose a measure's change by dimension into ranked movers + implication."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="explain_drivers",
            description=(
                "Explain WHY a measure changed. Given a measure (aggregate SQL "
                "expression) and two time windows, decomposes the change by "
                "dimension into ranked movers (member, delta, direction) and "
                "returns a one-line business implication. Use this to attribute a "
                "rise/drop to the dimensions and members that drove it."
            ),
            category="both",
            version="1.0.0",
            input_schema=ExplainDriversInput.model_json_schema(),
            output_schema=ExplainDriversOutput.model_json_schema(),
            max_retries=1,
            timeout_seconds=30,
            idempotent=True,
            tags=["explain", "attribution", "drivers", "explore"],
            examples=[
                {
                    "input": {
                        "data_source_id": "<ds-uuid>",
                        "measure_sql": "SUM(amount)",
                        "measure_label": "Revenue",
                        "dimensions": [{"table": "sales", "column": "channel"}],
                        "time_range": {"column": "order_date", "start": "2026-06-01", "end": "2026-07-01"},
                        "compare_range": {"column": "order_date", "start": "2026-05-01", "end": "2026-06-01"},
                    },
                    "description": "Attribute the month-over-month change in Revenue by channel",
                },
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return ExplainDriversInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return ExplainDriversOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        try:
            data = ExplainDriversInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        yield ToolStartEvent(
            type="tool.start",
            payload={
                "data_source_id": data.data_source_id,
                "measure_label": data.measure_label,
                "dimensions": [d.column for d in data.dimensions],
            },
        )

        # When the feature is off, behave as a no-op (no leak, never raises).
        if not flags.EXPLAIN_DRIVERS:
            output = ExplainDriversOutput(
                success=True, message="Explain drivers is not enabled."
            )
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {"summary": "Explain drivers disabled; no attribution run."},
                },
            )
            return

        db = runtime_ctx.get("db")
        organization = runtime_ctx.get("organization")
        if not db or not organization:
            yield ToolErrorEvent(
                type="tool.error",
                payload={
                    "error": "Missing required runtime context (db, organization)",
                    "code": "MISSING_CONTEXT",
                },
            )
            return

        try:
            from app.services.explore.explain import explain_drivers

            payload = await explain_drivers(
                db,
                organization,
                data.data_source_id,
                measure_sql=data.measure_sql,
                measure_label=data.measure_label,
                dimensions=[d.model_dump() for d in data.dimensions],
                time_range=data.time_range,
                compare_range=data.compare_range,
                top_k=data.top_k,
                llm=runtime_ctx.get("model"),
                current_user=runtime_ctx.get("user"),
            )

            output = ExplainDriversOutput(
                success=True,
                lead_dimension=payload.get("lead_dimension"),
                dimensions=payload.get("dimensions", []),
                implication=payload.get("implication", ""),
            )
            lead = payload.get("lead_dimension") or "n/a"
            n_dims = len(payload.get("dimensions", []))
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {
                        "summary": (
                            f"Explained change in {data.measure_label} across {n_dims} "
                            f"dimension(s); lead={lead}. {payload.get('implication', '')}"
                        ),
                    },
                },
            )
        except Exception as e:
            # Service is fail-closed already; this guards the tool wiring itself.
            logger.warning("explain_drivers tool failed: %s", e, exc_info=True)
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Explain failed: {e}", "code": "EXPLAIN_FAILED"},
            )
