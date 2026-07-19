"""read_file agent tool — read a file from a file-based data source."""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, Type

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas import ToolEndEvent, ToolEvent, ToolStartEvent
from app.ai.tools.schemas.file_tools import ReadFileInput, ReadFileOutput
from app.data_sources.clients.base import Capability
from app.settings.hybrid_flags import flags

from ._file_tool_common import (
    attach_drive_file_to_session,
    load_attachment_payload,
    render_file_payload,
    resolve_attachment_file,
    resolve_file_client,
)


class ReadFileTool(Tool):
    # Capability the resolved connection must expose, and the label used in the
    # start event. Overridden by ReadEmailTool so the same read path backs a
    # mailbox (READ_EMAIL). Defaults keep the file tool byte-identical.
    _required_capability = Capability.READ_FILE
    _start_noun = "file"
    _operation_name = "read_file"

    @property
    def metadata(self) -> ToolMetadata:
        description = (
            "Read a file from a SharePoint / OneDrive / Google Drive connection "
            "AND attach it to the current conversation as a session file. "
            "USE THIS — not inspect_data — whenever you need to analyze a file "
            "that came from list_files or search_files on a Drive connection. "
            "Tabular files (CSV, Excel, Google Sheets) are returned as CSV plus "
            "a `session_file_id` you can pass to inspect_data / create_data / "
            "read_excel_as_csv exactly like an uploaded file. Text and JSON "
            "are returned inline. Binary files return their size only."
        )
        # When bounded reads are on, tell the model the returned excerpt is
        # complete-for-purpose so it doesn't re-read the same file_id in a loop.
        if flags.FILE_READ_BOUNDED:
            description += (
                " Content is capped to a bounded excerpt (truncated=true with "
                "bytes_total set when capped) — do NOT re-read the same file_id; "
                "use the returned session_file_id for deeper analysis."
            )
        return ToolMetadata(
            name="read_file",
            description=description,
            category="research",
            input_schema=ReadFileInput.model_json_schema(),
            output_schema=ReadFileOutput.model_json_schema(),
            idempotent=True,
            timeout_seconds=60,
            tags=["files", "sharepoint", "onedrive", "drive", "read"],
            requires_capability="read_file",
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return ReadFileInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return ReadFileOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        data = ReadFileInput(**tool_input)
        yield ToolStartEvent(type="tool.start", payload={
            "title": f"Reading {self._start_noun} {data.file_id}",
            "connection_id": data.connection_id,
        })

        bounded = bool(flags.FILE_READ_BOUNDED)

        # --- Conversation attachment branch (HYBRID_ATTACHMENT_TOOLS) --------
        # When the given id is an uploaded File linked to this report, read its
        # bytes directly (bypassing the Drive client). Fail-soft: any miss falls
        # through to the normal Drive path so OFF is byte-identical.
        if flags.ATTACHMENT_TOOLS:
            att, _att_err = await resolve_attachment_file(runtime_ctx, data.file_id)
            if att is not None:
                try:
                    payload = await load_attachment_payload(att, sheet=data.sheet)
                except Exception as e:
                    err = f"read_file (attachment) failed: {e}"
                    yield ToolEndEvent(type="tool.end", payload={
                        "output": {
                            "success": False,
                            "connection_id": data.connection_id,
                            "file_id": data.file_id,
                            "error": err,
                        },
                        "observation": {"summary": err, "success": False},
                    })
                    return
                rendered = render_file_payload(
                    name=getattr(att, "filename", None), payload=payload,
                    max_rows=data.max_rows, max_chars=data.max_chars, bounded=bounded,
                )
                output = {
                    "success": True,
                    "connection_id": data.connection_id,
                    "file_id": data.file_id,
                    # The attachment IS already a session File — hand its id back.
                    "session_file_id": str(att.id),
                    **rendered,
                }
                summary_bits = [f"Read attachment {getattr(att, 'filename', data.file_id)}",
                                rendered.get("content_type", "?")]
                if rendered.get("truncated"):
                    summary_bits.append("(truncated)")
                yield ToolEndEvent(type="tool.end", payload={
                    "output": output,
                    "observation": {"summary": " — ".join(summary_bits), "success": True},
                })
                return

        client, err = await resolve_file_client(
            runtime_ctx, data.connection_id, self._required_capability
        )
        if err:
            yield ToolEndEvent(type="tool.end", payload={
                "output": {
                    "success": False,
                    "connection_id": data.connection_id,
                    "file_id": data.file_id,
                    "error": err,
                },
                "observation": {"summary": err, "success": False},
            })
            return

        # Best-effort PDF page selection — clients accept **_ so an unsupported
        # page_range is silently ignored. Only threaded when bounded reads are on
        # so the OFF path calls aread_file identically to before.
        read_kwargs = {"sheet": data.sheet}
        if bounded and data.page_range:
            read_kwargs["page_range"] = data.page_range
        try:
            payload = await client.aread_file(data.file_id, **read_kwargs)
        except Exception as e:
            err = f"read_file failed: {e}"
            yield ToolEndEvent(type="tool.end", payload={
                "output": {
                    "success": False,
                    "connection_id": data.connection_id,
                    "file_id": data.file_id,
                    "error": err,
                },
                "observation": {"summary": err, "success": False},
            })
            return

        rendered = render_file_payload(
            name=None, payload=payload, max_rows=data.max_rows,
            max_chars=data.max_chars, bounded=bounded,
        )

        # Persist the file as a session attachment so the existing analysis
        # stack (inspect_data, read_excel_as_csv, create_data) can pick it up.
        # We serialize from the parsed payload — no second download. For
        # tabular files this means xlsx loses its sheet structure (becomes
        # csv); for analysis that's exactly what those tools want anyway.
        session_file_id = await _persist_session_file(
            runtime_ctx, file_id=data.file_id, payload=payload,
        )

        output = {
            "success": True,
            "connection_id": data.connection_id,
            "file_id": data.file_id,
            **rendered,
        }
        if session_file_id:
            output["session_file_id"] = session_file_id
        # render_file_payload set file_name=None; remove if empty
        if output.get("file_name") is None:
            output.pop("file_name", None)

        summary_bits = [f"Read {data.file_id}", rendered.get("content_type", "?")]
        if rendered.get("content_type") == "tabular":
            summary_bits.append(f"{rendered.get('row_count')} rows × {rendered.get('col_count')} cols")
        if rendered.get("truncated"):
            summary_bits.append("(truncated)")

        yield ToolEndEvent(type="tool.end", payload={
            "output": output,
            "observation": {"summary": " — ".join(summary_bits), "success": True},
        })


async def _persist_session_file(
    runtime_ctx: Dict[str, Any], *, file_id: str, payload: Any,
) -> Optional[str]:
    """Serialize the parsed payload back to bytes + attach to current report.

    Tabular  → CSV bytes, filename `<file_id>.csv`
    Text/JSON → utf-8 bytes, filename `<file_id>.txt` or `.json`
    Binary   → raw bytes, filename `<file_id>.bin`

    Returns the resulting session File id, or None if attach was skipped.
    """
    import io
    import json
    import pandas as pd

    name: str
    content: bytes
    mime: Optional[str] = None

    if isinstance(payload, pd.DataFrame):
        buf = io.StringIO()
        payload.to_csv(buf, index=False)
        content = buf.getvalue().encode("utf-8")
        name = f"{file_id}.csv"
        mime = "text/csv"
    elif isinstance(payload, (dict, list)):
        content = json.dumps(payload, default=str, ensure_ascii=False).encode("utf-8")
        name = f"{file_id}.json"
        mime = "application/json"
    elif isinstance(payload, str):
        content = payload.encode("utf-8")
        name = f"{file_id}.txt"
        mime = "text/plain"
    elif isinstance(payload, (bytes, bytearray)):
        content = bytes(payload)
        name = f"{file_id}.bin"  # _ATTACHABLE_BY_EXT skips .bin → won't persist
    else:
        return None

    return await attach_drive_file_to_session(
        runtime_ctx, filename=name, content_bytes=content, mime_type=mime,
    )
