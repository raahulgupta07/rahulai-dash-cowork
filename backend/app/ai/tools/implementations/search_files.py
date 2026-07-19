"""search_files agent tool — free-text search over a file-based data source."""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, Type

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas import ToolEndEvent, ToolEvent, ToolStartEvent
from app.ai.tools.schemas.file_tools import FileEntry, SearchFilesInput, SearchFilesOutput
from app.data_sources.clients.base import Capability

from app.settings.hybrid_flags import flags

from ._file_tool_common import resolve_file_client


def _compact_listing(entries: list, limit: int = 25) -> str:
    """A short, model-readable 'name (id)' list for the observation summary."""
    bits = []
    for e in entries[:limit]:
        name = e.get("name") or e.get("path") or "?"
        bits.append(f"{name} ({e.get('id')})")
    more = "" if len(entries) <= limit else f" …+{len(entries) - limit} more"
    return "; ".join(bits) + more


class SearchFilesTool(Tool):
    # Capability the resolved connection must expose, plus the nouns used in the
    # start event / summary. Overridden by SearchEmailsTool so the same search
    # path backs a mailbox (SEARCH_EMAILS). Defaults keep the file tool
    # byte-identical.
    _required_capability = Capability.SEARCH_FILES
    _item_noun = "file"
    _start_noun = "files"
    _operation_name = "search_files"

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="search_files",
            description=(
                "Search files by free-text query in a SharePoint, OneDrive, or "
                "Google Drive connection. Searches BOTH filename AND file "
                "content (Docs, Sheets, Excel, Word, PDF, plain text are all "
                "indexed) — relevance-ranked. Prefer this over list_files when "
                "the user mentions a filename, topic, or term that could be "
                "inside a file. For 'list everything in X folder' use list_files; "
                "for 'show me .xlsx files' use list_files with name_pattern. "
                "Returns up to ~50 matches with their IDs — pass an ID to "
                "read_file to fetch contents."
            ),
            category="research",
            input_schema=SearchFilesInput.model_json_schema(),
            output_schema=SearchFilesOutput.model_json_schema(),
            idempotent=True,
            timeout_seconds=30,
            tags=["files", "sharepoint", "onedrive", "drive", "search"],
            requires_capability="search_files",
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return SearchFilesInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return SearchFilesOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        data = SearchFilesInput(**tool_input)
        yield ToolStartEvent(type="tool.start", payload={
            "title": f"Searching {self._start_noun}: {data.query!r}",
            "connection_id": data.connection_id,
        })

        client, err = await resolve_file_client(
            runtime_ctx, data.connection_id, self._required_capability
        )
        if err:
            yield ToolEndEvent(type="tool.end", payload={
                "output": {
                    "success": False,
                    "connection_id": data.connection_id,
                    "query": data.query,
                    "error": err,
                },
                "observation": {"summary": err, "success": False},
            })
            return

        try:
            files = await client.asearch_files(data.query)
        except Exception as e:
            err = f"search_files failed: {e}"
            yield ToolEndEvent(type="tool.end", payload={
                "output": {
                    "success": False,
                    "connection_id": data.connection_id,
                    "query": data.query,
                    "error": err,
                },
                "observation": {"summary": err, "success": False},
            })
            return

        files = files[: data.max_results]
        entries = [FileEntry(
            id=f.get("id"),
            name=f.get("name"),
            path=f.get("path") if isinstance(f.get("path"), str) else None,
            mime_type=f.get("mime_type"),
            size=f.get("size"),
            modified_at=f.get("modified_at"),
            web_url=f.get("web_url"),
        ).model_dump() for f in files]

        summary = f"Found {len(entries)} {self._item_noun}(s) matching '{data.query}'"
        if flags.ATTACHMENT_TOOLS and entries:
            summary += ": " + _compact_listing(entries)

        yield ToolEndEvent(type="tool.end", payload={
            "output": {
                "success": True,
                "connection_id": data.connection_id,
                "query": data.query,
                "file_count": len(entries),
                "files": entries,
            },
            "observation": {
                "summary": summary,
                "success": True,
            },
        })
