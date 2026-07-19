"""grep_files agent tool — line-level regex search inside ONE file.

Deterministic (no LLM). Reads a Drive file (via the read capability) OR a
conversation attachment (HYBRID_ATTACHMENT_TOOLS), flattens it to text lines,
and returns the lines matching a regex — so the agent can locate a value in a
big file without pulling the whole thing back into context.

Hidden from the planner when ``flags.GREP_FILES`` is OFF via the catalog filter
in ``app/ai/registry.py`` (GREP_FILES_TOOLS). Auto-registered by living in
implementations/ and subclassing Tool.
"""
from __future__ import annotations

import re
from typing import Any, AsyncIterator, Dict, Type

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas import ToolEndEvent, ToolEvent, ToolStartEvent
from app.ai.tools.schemas.file_tools import GrepFilesInput, GrepFilesOutput
from app.data_sources.clients.base import Capability
from app.settings.hybrid_flags import flags

from ._file_tool_common import (
    load_attachment_payload,
    payload_to_lines,
    resolve_attachment_file,
    resolve_file_client,
)


class GrepFilesTool(Tool):
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="grep_files",
            description=(
                "Search inside a single file line-by-line with a regular "
                "expression and return only the matching lines (with line "
                "numbers). Use this instead of read_file when you only need to "
                "FIND where a value/keyword appears in a large file (Drive file "
                "from list_files/search_files, or a conversation attachment). "
                "Tabular files are searched as CSV rows; JSON as pretty-printed "
                "text."
            ),
            category="research",
            input_schema=GrepFilesInput.model_json_schema(),
            output_schema=GrepFilesOutput.model_json_schema(),
            idempotent=True,
            timeout_seconds=60,
            tags=["files", "sharepoint", "onedrive", "drive", "grep", "search"],
            requires_capability="read_file",
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return GrepFilesInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return GrepFilesOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        data = GrepFilesInput(**tool_input)
        yield ToolStartEvent(type="tool.start", payload={
            "title": f"grep {data.pattern!r} in {data.file_id}",
            "connection_id": data.connection_id,
        })

        def _fail(msg: str):
            return ToolEndEvent(type="tool.end", payload={
                "output": {
                    "success": False,
                    "file_id": data.file_id,
                    "connection_id": data.connection_id,
                    "pattern": data.pattern,
                    "error": msg,
                },
                "observation": {"summary": msg, "success": False},
            })

        # Compile the regex up-front — a bad pattern is a clean failure.
        try:
            rx = re.compile(data.pattern, re.IGNORECASE if data.ignore_case else 0)
        except re.error as e:
            yield _fail(f"Invalid regex: {e}")
            return

        # --- Resolve the file to text lines ---------------------------------
        file_name = None
        payload = None
        try:
            att = None
            if flags.ATTACHMENT_TOOLS:
                att, _ = await resolve_attachment_file(runtime_ctx, data.file_id)
            if att is not None:
                file_name = getattr(att, "filename", None)
                payload = await load_attachment_payload(att, sheet=data.sheet)
            else:
                if not data.connection_id:
                    yield _fail(
                        "connection_id is required to grep a Drive file "
                        "(file_id is not a conversation attachment)."
                    )
                    return
                client, err = await resolve_file_client(
                    runtime_ctx, data.connection_id, Capability.READ_FILE
                )
                if err:
                    yield _fail(err)
                    return
                payload = await client.aread_file(data.file_id, sheet=data.sheet)
        except Exception as e:
            yield _fail(f"grep_files failed to read {data.file_id}: {e}")
            return

        lines = payload_to_lines(payload)
        n = len(lines)

        # Pass 1: find matching line indices, capped at max_matches.
        hit_idx = []
        truncated = False
        for i, line in enumerate(lines):
            if rx.search(line):
                if len(hit_idx) >= data.max_matches:
                    truncated = True
                    break
                hit_idx.append(i)

        # Pass 2: expand each hit by context_lines, de-dup overlapping windows
        # while preserving order.
        seen = set()
        deduped = []
        for i in hit_idx:
            lo = max(0, i - data.context_lines)
            hi = min(n, i + data.context_lines + 1)
            for j in range(lo, hi):
                if j in seen:
                    continue
                seen.add(j)
                deduped.append({"line_no": j + 1, "line": lines[j], "path": file_name})

        summary = f"{len(hit_idx)} match(es) for {data.pattern!r} in {file_name or data.file_id}"
        if truncated:
            summary += f" (capped at {data.max_matches})"

        yield ToolEndEvent(type="tool.end", payload={
            "output": {
                "success": True,
                "file_id": data.file_id,
                "connection_id": data.connection_id,
                "file_name": file_name,
                "pattern": data.pattern,
                "matches": deduped,
                "match_count": len(hit_idx),
                "truncated": truncated,
            },
            "observation": {"summary": summary, "success": True},
        })
