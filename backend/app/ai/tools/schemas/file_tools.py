"""Input/output schemas for file-source agent tools (SharePoint, OneDrive,
Google Drive, and any future client declaring the LIST_FILES / READ_FILE /
SEARCH_FILES capabilities)."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class FileEntry(BaseModel):
    id: str = Field(..., description="Opaque file identifier — pass to read_file.")
    name: str
    path: Optional[str] = None
    mime_type: Optional[str] = None
    size: Optional[int] = None
    modified_at: Optional[str] = None
    web_url: Optional[str] = None


# ----------------------------------------------------------- list_files


class ListFilesInput(BaseModel):
    connection_id: str = Field(
        ...,
        description=(
            "ID of the file-source connection to list (SharePoint, OneDrive, "
            "Google Drive). The connection must be attached to the current agent."
        ),
    )
    folder_id: Optional[str] = Field(
        None,
        description=(
            "Optional folder ID returned by a previous list_files call. "
            "Leave blank to use the connection's configured root."
        ),
    )
    recursive: bool = Field(
        False,
        description="Include files in subfolders. Off by default to keep results focused.",
    )
    name_pattern: Optional[str] = Field(
        None,
        description=(
            "Optional glob pattern (fnmatch syntax) to filter filenames — e.g. "
            "'*.xlsx', 'Book *.xlsx', 'Q?_*.csv'. Case-insensitive. Saves a "
            "roundtrip vs listing everything and filtering client-side."
        ),
    )


class ListFilesOutput(BaseModel):
    success: bool
    connection_id: str
    file_count: int = 0
    files: List[FileEntry] = Field(default_factory=list)
    truncated: bool = False
    error: Optional[str] = None


# ----------------------------------------------------------- read_file


class ReadFileInput(BaseModel):
    connection_id: str = Field(
        ...,
        description=(
            "ID of the file source attached to this agent. Either the "
            "Connection ID or the DataSource (agent) ID is accepted — when "
            "the agent has one file connection, passing the agent's own ID "
            "is the simplest path."
        ),
    )
    file_id: str = Field(
        ...,
        description=(
            "Opaque file ID returned in the `id` field by list_files or "
            "search_files (NOT the readable `name` field). A filename like "
            "'Book 7.xlsx' will be resolved as a fallback, but using the id "
            "is faster and unambiguous."
        ),
    )
    sheet: Optional[str] = Field(
        None,
        description="For Excel / Google Sheets only: sheet name. Defaults to the first sheet.",
    )
    max_rows: int = Field(
        default=1000,
        ge=1,
        le=100000,
        description="For tabular files: max rows to return. Extra rows are dropped; truncated=true is set.",
    )
    max_chars: int = Field(
        default=20000,
        ge=100,
        le=500000,
        description="For text files: max characters to return.",
    )
    page_range: Optional[str] = Field(
        None,
        description=(
            "PDF only: 1-based page range to read, e.g. '3-7' or '5'. "
            "Best-effort — ignored for non-PDF files and for clients that "
            "don't support page selection."
        ),
    )


class ReadFileOutput(BaseModel):
    success: bool
    connection_id: str
    file_id: str
    file_name: Optional[str] = None
    content_type: str = Field(
        default="unknown",
        description="One of: tabular, text, json, binary, unknown.",
    )
    csv: Optional[str] = None  # for tabular
    text: Optional[str] = None  # for text/json/document
    row_count: Optional[int] = None
    col_count: Optional[int] = None
    truncated: bool = False
    byte_count: Optional[int] = None  # for binary
    # Bounded-read markers (HYBRID_FILE_READ_BOUNDED): when content was capped,
    # bytes_total is the full length of the source text/csv and offset is where
    # the returned excerpt starts (always 0 today). Present so the model knows
    # content WAS returned and it need not re-read the same file_id.
    bytes_total: Optional[int] = None
    offset: Optional[int] = None
    # Set when the file was persisted as a session File attached to the
    # current report. Pass this ID to inspect_data / read_excel_as_csv /
    # create_data exactly like a user-uploaded file.
    session_file_id: Optional[str] = Field(
        default=None,
        description="Session file id you can pass to inspect_data / create_data / read_excel_as_csv. None for files that aren't attachable (oversize, unknown binary).",
    )
    error: Optional[str] = None


# --------------------------------------------------------- search_files


class SearchFilesInput(BaseModel):
    connection_id: str = Field(
        ...,
        description=(
            "ID of the file source attached to this agent. Either the "
            "Connection ID or the DataSource (agent) ID is accepted — when "
            "the agent has one file connection, passing the agent's own ID "
            "is the simplest path."
        ),
    )
    query: str = Field(..., description="Free-text search query — matches filename / content depending on the provider.")
    max_results: int = Field(default=50, ge=1, le=500)


class SearchFilesOutput(BaseModel):
    success: bool
    connection_id: str
    query: str
    file_count: int = 0
    files: List[FileEntry] = Field(default_factory=list)
    error: Optional[str] = None


# ----------------------------------------------------------- grep_files


class GrepFilesInput(BaseModel):
    file_id: str = Field(
        ...,
        description=(
            "Opaque file ID (from list_files / search_files) OR a conversation "
            "attachment (uploaded file) ID to grep line-by-line."
        ),
    )
    pattern: str = Field(..., description="Python regular expression to match per line.")
    connection_id: Optional[str] = Field(
        None,
        description=(
            "ID of the file source attached to this agent (Connection ID or the "
            "DataSource/agent ID). Optional when file_id is a conversation "
            "attachment."
        ),
    )
    sheet: Optional[str] = Field(
        None,
        description="For Excel / Google Sheets only: sheet name. Defaults to the first sheet.",
    )
    max_matches: int = Field(default=50, ge=1, le=1000)
    context_lines: int = Field(
        default=0, ge=0, le=20,
        description="Lines of context to include before AND after each match.",
    )
    ignore_case: bool = Field(default=True)


class GrepMatch(BaseModel):
    line_no: int
    line: str
    path: Optional[str] = None


class GrepFilesOutput(BaseModel):
    success: bool
    file_id: str
    connection_id: Optional[str] = None
    file_name: Optional[str] = None
    pattern: str = ""
    matches: List[GrepMatch] = Field(default_factory=list)
    match_count: int = 0
    truncated: bool = False
    error: Optional[str] = None
