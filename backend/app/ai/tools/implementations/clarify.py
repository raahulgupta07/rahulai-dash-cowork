import copy
from typing import AsyncIterator, Dict, Any, Type
from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas import ClarifyInput, ClarifyOutput
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolEndEvent,
)


# --- HYBRID_CLARIFY_MULTI (upstream #693) -----------------------------------
# The per-question ``multi_select`` flag is advertised to the model ONLY when the
# flag is on. The tool registry caches metadata at boot (env-default flags), so
# per-org gating happens at CALL TIME in ``registry.get_catalog_for_plan_type``:
# the metadata below STRIPS ``multi_select`` (flag-OFF baseline is byte-identical),
# and the registry re-adds it via ``apply_clarify_multi_select`` when the org's
# flag is on.
_MULTI_SELECT_SCHEMA_PROP = {
    "type": "boolean",
    "default": False,
    "title": "Multi Select",
    "description": (
        "Set true when the user may legitimately pick SEVERAL of the options at "
        "once (select-all-that-apply). The user checks all that apply and confirms "
        "once; the chosen options come back joined into a single answer. Omit "
        "(false) for mutually-exclusive choices."
    ),
}
_MULTI_SELECT_DESC_NOTE = (
    " For a question whose options are additive (the user may want several at "
    "once, e.g. which metrics/segments to include), set `multi_select: true` on "
    "that question — it renders as checkboxes with one confirm."
)


def apply_clarify_multi_select(entry: Dict[str, Any]) -> None:
    """Mutate a clarify catalog entry (in place) so the model sees the optional
    per-question ``multi_select`` flag. Called by the tool registry at catalog
    build time only when HYBRID_CLARIFY_MULTI is on. Deep-copies the shared,
    boot-cached schema before mutating so an ON org never leaks the field into a
    later OFF org's catalog. Fail-soft: never raises."""
    try:
        schema = copy.deepcopy(entry.get("schema"))
        if isinstance(schema, dict):
            defs = schema.get("$defs") or schema.get("definitions")
            q = defs.get("ClarifyQuestion") if isinstance(defs, dict) else None
            props = q.get("properties") if isinstance(q, dict) else None
            if isinstance(props, dict) and "multi_select" not in props:
                props["multi_select"] = dict(_MULTI_SELECT_SCHEMA_PROP)
            entry["schema"] = schema
        desc = entry.get("description")
        if isinstance(desc, str) and "multi_select" not in desc:
            entry["description"] = desc + _MULTI_SELECT_DESC_NOTE
    except Exception:
        return


class ClarifyTool(Tool):
    """Clarify tool — ask the user one or more questions before proceeding.

    All questions are rendered as an interactive form in the UI (chip-pickers
    for enumerated options, text inputs for free-form answers). The user fills
    in every answer and submits them in a single reply, which re-enters the
    agent loop with the answers as context.
    """

    @property
    def metadata(self) -> ToolMetadata:
        # Strip ``multi_select`` from the boot-cached schema so the flag-OFF
        # catalog advertised to the model is byte-identical to before the #693
        # port. The registry re-adds it at call time when HYBRID_CLARIFY_MULTI is
        # on (see apply_clarify_multi_select).
        input_schema = ClarifyInput.model_json_schema()
        try:
            _q = (input_schema.get("$defs") or {}).get("ClarifyQuestion") or {}
            (_q.get("properties") or {}).pop("multi_select", None)
        except Exception:
            pass
        return ToolMetadata(
            name="clarify",
            description=(
                "Ask the user one or more clarifying questions before proceeding. "
                "Each question is rendered as an interactive form row: "
                "a chip-picker when `options` is supplied, a text field otherwise. "
                "Use `options` for enumerable choices; include 'Other…' when the list may not cover every case. "
                "The agent loop pauses until the user submits all answers."
            ),
            category="action",
            version="2.0.0",
            input_schema=input_schema,
            output_schema=ClarifyOutput.model_json_schema(),
            max_retries=1,
            timeout_seconds=10,
            idempotent=True,
            required_permissions=[],
            tags=["clarification", "questions", "user-interaction"],
            examples=[
                {
                    "input": {
                        "questions": [
                            {
                                "text": "Which date range should I use?",
                                "options": [
                                    "Last 7 days",
                                    "Last 30 days",
                                    "Last 90 days",
                                    "Year to date",
                                    "Other…",
                                ],
                            },
                            {
                                "text": "Which metric should I focus on?",
                                "options": ["Revenue", "Orders", "Sessions", "Conversion rate", "Other…"],
                            },
                        ],
                        "context": "report scope is ambiguous — need date range and primary KPI before querying",
                    },
                    "description": "ask the user to pick a date range and metric before building a report",
                },
                {
                    "input": {
                        "questions": [
                            {
                                "text": "What should the chart title be?",
                            }
                        ],
                        "context": "user did not specify a title",
                    },
                    "description": "ask a single free-form question",
                },
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return ClarifyInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return ClarifyOutput

    async def run_stream(self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]) -> AsyncIterator[ToolEvent]:
        data = ClarifyInput(**tool_input)

        yield ToolStartEvent(
            type="tool.start",
            payload={"questions": [q.model_dump() for q in data.questions], "context": data.context},
        )

        n = len(data.questions)
        summary = f"Awaiting user answers to {n} question{'s' if n != 1 else ''}"
        if data.context:
            summary += f": {data.context}"

        # Build a plain-text representation for the final_answer (shown if the
        # component is not rendered, e.g. in non-UI contexts).
        final_answer = "\n\n".join(
            q.text + (
                "\n" + " / ".join(q.options) if q.options else ""
            )
            for q in data.questions
        )

        yield ToolEndEvent(
            type="tool.end",
            payload={
                "output": {"status": "awaiting_response"},
                "observation": {
                    "summary": summary,
                    "artifacts": [],
                    "analysis_complete": True,
                    "final_answer": final_answer,
                },
            },
        )
