"""Shared helpers for file-source agent tools.

Resolves a data_source_id from runtime_ctx to a constructed DataSourceClient
(with per-user OAuth applied), verifies the requested capability, and renders
read_file output into the LLM-friendly shape expected by the tool's schema.
"""
from __future__ import annotations

import io
import json
import logging
import os
import uuid
from typing import Any, Dict, Optional, Tuple

import aiofiles
import pandas as pd
from sqlalchemy import select

from app.data_sources.clients.base import Capability, DataSourceClient

logger = logging.getLogger(__name__)


FILE_SOURCE_TYPES = {
    "sharepoint", "onedrive", "google_drive", "outlook_mail", "gmail_mail",
    "network_dir", "s3",
}


async def resolve_file_data_source(
    runtime_ctx: Dict[str, Any],
    connection_id: str,
) -> Tuple[Optional[Any], Optional[str]]:
    """Same accept-either-id semantics as resolve_file_client, but returns
    the DataSource that owns the file-source connection. Used by list_files
    which reads the cached catalog rather than calling the upstream client.

    Returns (data_source, error). On error, data_source is None.
    """
    report = runtime_ctx.get("report")
    if not report:
        return None, "No report context — list_files needs an active agent."
    sid = str(connection_id or "").strip()
    sid_l = sid.lower()
    # Accept a connection id, a data_source id, OR either's NAME — the model
    # frequently addresses a source by the label it sees (e.g. the connection
    # name "Employees SharePoint") rather than the internal UUID.
    file_choices = []  # (name, id) for the error message
    for ds in (report.data_sources or []):
        for conn in (ds.connections or []):
            if conn.type in FILE_SOURCE_TYPES:
                file_choices.append(((getattr(conn, "name", "") or "").strip(), conn.id))
        if str(ds.id) == sid:
            return ds, None
        if sid_l and (getattr(ds, "name", "") or "").strip().lower() == sid_l:
            return ds, None
        for conn in (ds.connections or []):
            if conn.type not in FILE_SOURCE_TYPES:
                continue
            if str(conn.id) == sid:
                return ds, None
            if sid_l and (getattr(conn, "name", "") or "").strip().lower() == sid_l:
                return ds, None
    choices = ", ".join(f"'{n}' (id: {i})" for n, i in file_choices) or "(none attached)"
    return None, (
        f"Invalid file-source selection: '{connection_id}' does not match any file "
        f"source attached to this agent. This is NOT a disconnection — the attached "
        f"source(s) are still connected. Retry with one of: {choices}."
    )


async def resolve_file_client(
    runtime_ctx: Dict[str, Any],
    connection_id: str,
    required_capability: Capability,
) -> Tuple[Optional[DataSourceClient], Optional[str]]:
    """Resolve an ID to a constructed file client.

    The `connection_id` arg accepts either:
      - a Connection ID (preferred), OR
      - a DataSource (agent) ID — we then pick its first attached file-source
        connection. The LLM frequently confuses these because the agent
        surface refers to itself by data_source_id; resolving both makes the
        tool robust to that.

    Returns (client, error_message). On error, client is None.
    Validates: db/org context present, resolved connection belongs to the
    current agent, type is a file source, client declares the capability.
    """
    db = runtime_ctx.get("db")
    organization = runtime_ctx.get("organization")
    report = runtime_ctx.get("report")
    current_user = runtime_ctx.get("user")

    if not db or not organization:
        return None, "Missing database session or organization context."

    # The agent's attached file-source connections form the allow-list AND the
    # resolution target. We only ever resolve to something on this list, so the
    # forgiving fallbacks below can never reach a connection the current report
    # isn't already built on. Restrict to ACTIVE connections on ACTIVE data
    # sources — a disabled agent/connection is not a valid target.
    attached: list = []  # (ds, conn)
    if report:
        for ds in (report.data_sources or []):
            if not getattr(ds, "is_active", True):
                continue
            for conn in (ds.connections or []):
                if conn.type in FILE_SOURCE_TYPES and getattr(conn, "is_active", True):
                    attached.append((ds, conn))

    sid = str(connection_id or "").strip()
    sid_l = sid.lower()

    resolved_conn = None
    resolved_ds = None

    if report:
        # Resolve forgivingly — the model frequently passes the agent's name or
        # its data_source id instead of the connection id. Order: exact
        # connection id → data_source id → data_source NAME → connection NAME →
        # (if the agent has exactly one file connection) that connection
        # regardless of the guess.
        for ds, conn in attached:
            if str(conn.id) == sid:
                resolved_ds, resolved_conn = ds, conn
                break
        if resolved_conn is None:
            for ds, conn in attached:
                if str(ds.id) == sid:
                    resolved_ds, resolved_conn = ds, conn
                    break
        if resolved_conn is None and sid_l:
            for ds, conn in attached:
                if (getattr(ds, "name", "") or "").strip().lower() == sid_l:
                    resolved_ds, resolved_conn = ds, conn
                    break
        # Match the CONNECTION's own name too — the model often passes the label
        # it sees (e.g. "Employees SharePoint"), which is the connection name,
        # not the data_source name. Without this, a multi-connection agent
        # rejects a valid-but-name-addressed selection, and the model tends to
        # misreport that rejection to the user as "SharePoint is disconnected".
        if resolved_conn is None and sid_l:
            for ds, conn in attached:
                if (getattr(conn, "name", "") or "").strip().lower() == sid_l:
                    resolved_ds, resolved_conn = ds, conn
                    break
        if resolved_conn is None and len(attached) == 1:
            resolved_ds, resolved_conn = attached[0]
            logger.info(
                "resolve_file_client: '%s' matched no id/name; using the agent's "
                "only file connection %s (%s).",
                connection_id, resolved_conn.id, resolved_conn.name,
            )

        if resolved_conn is None:
            # A bad SELECTION, not a connectivity problem. Be explicit so the
            # model retries with a valid identifier instead of telling the user
            # the source is disconnected (these connections are attached and
            # remain connected — auth is checked separately, below).
            choices = ", ".join(
                f"'{(getattr(conn, 'name', '') or '').strip()}' (id: {conn.id})"
                for _, conn in attached
            ) or "(none attached)"
            return None, (
                f"Invalid file-source selection: '{connection_id}' does not match any "
                f"file source attached to this agent. This is NOT a disconnection — "
                f"the attached source(s) are still connected. Retry with one of: {choices}."
            )

        # Access guard: never operate on a data source the current user can't
        # access — not even via the forgiving fallbacks above. Skipped only when
        # there's no user in context (standalone/system callers). Fail-open on a
        # resolver error (matches the existing trust in report.data_sources); a
        # definitive "no" blocks.
        if current_user is not None and resolved_ds is not None:
            try:
                from app.core.permission_resolver import user_can_access_data_source
                allowed = await user_can_access_data_source(
                    db, str(current_user.id), str(organization.id), resolved_ds
                )
            except Exception:
                allowed = True
            if not allowed:
                return None, (
                    f"You do not have access to the data source "
                    f"'{getattr(resolved_ds, 'name', '?')}'."
                )
    else:
        # No report scope — direct DB lookup (standalone tool calls / tests).
        from app.models.connection import Connection
        result = await db.execute(
            select(Connection).where(
                Connection.id == sid,
                Connection.organization_id == str(organization.id),
                Connection.type.in_(list(FILE_SOURCE_TYPES)),
                Connection.is_active == True,  # noqa: E712
            )
        )
        resolved_conn = result.scalar_one_or_none()
        if not resolved_conn:
            return None, f"Connection '{connection_id}' not found or not a file source."

    from app.services.connection_service import ConnectionService

    service = ConnectionService()
    try:
        client = await service.construct_client(db, resolved_conn, current_user)
    except Exception as e:
        return None, f"Failed to construct client: {e}"

    if required_capability not in getattr(client, "capabilities", set()):
        return None, (
            f"Connection '{resolved_conn.name}' does not support {required_capability.value}."
        )

    # Stash the resolved connection so tools can inspect its auth policy (e.g.
    # list_files listing live-per-user for per-user OAuth sources) without a
    # second lookup.
    try:
        client._bow_connection = resolved_conn
    except Exception:
        pass

    return client, None


def render_file_payload(
    name: str, payload: Any, max_rows: int, max_chars: int, bounded: bool = False,
) -> Dict[str, Any]:
    """Turn whatever read_file returned into the ReadFileOutput shape.

    ``bounded`` (HYBRID_FILE_READ_BOUNDED): when True, a truncated text/json/csv
    result also carries ``bytes_total`` (full source length) + ``offset`` (0)
    so the model knows content was returned and need not re-read the same file.
    ``bounded=False`` is byte-identical to the historic output.
    """
    out: Dict[str, Any] = {"file_name": name}

    if isinstance(payload, pd.DataFrame):
        truncated = len(payload) > max_rows
        df = payload.head(max_rows) if truncated else payload
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        out.update({
            "content_type": "tabular",
            "csv": buf.getvalue(),
            "row_count": int(len(df)),
            "col_count": int(len(df.columns)),
            "truncated": truncated,
        })
        if bounded and truncated:
            out["bytes_total"] = int(len(payload))  # total ROW count for tabular
            out["offset"] = 0
        return out

    if isinstance(payload, str):
        truncated = len(payload) > max_chars
        out.update({
            "content_type": "text",
            "text": payload[:max_chars],
            "truncated": truncated,
        })
        if bounded and truncated:
            out["bytes_total"] = len(payload)
            out["offset"] = 0
        return out

    if isinstance(payload, (dict, list)):
        text = json.dumps(payload, default=str, ensure_ascii=False)
        truncated = len(text) > max_chars
        out.update({
            "content_type": "json",
            "text": text[:max_chars],
            "truncated": truncated,
        })
        if bounded and truncated:
            out["bytes_total"] = len(text)
            out["offset"] = 0
        return out

    if isinstance(payload, (bytes, bytearray)):
        out.update({
            "content_type": "binary",
            "byte_count": len(payload),
            "truncated": False,
        })
        return out

    out.update({"content_type": "unknown", "text": str(payload)[:max_chars]})
    return out


# Mime types we treat as "worth attaching as a session file" — i.e. things
# inspect_data / read_excel_as_csv / create_data already know how to analyse.
# Binaries we don't recognize aren't attached (the agent gets just the byte
# count) to avoid clutter and accidental persistence of large unknown files.
_ATTACHABLE_BY_EXT = {
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "json": "application/json",
    "txt": "text/plain",
    "md": "text/markdown",
    "pdf": "application/pdf",
}

# Hard cap on auto-attach size. Larger files still return content inline but
# don't get persisted — the agent should reach for a more specific reader.
_ATTACH_MAX_BYTES = 50 * 1024 * 1024  # 50 MB


async def attach_drive_file_to_session(
    runtime_ctx: Dict[str, Any],
    *,
    filename: str,
    content_bytes: bytes,
    mime_type: Optional[str] = None,
) -> Optional[str]:
    """Persist Drive file bytes as a session File and link to the current report.

    Mirrors what `file_service.upload_file` does for user uploads — once the
    file lands in the same File table that inspect_data / read_excel_as_csv /
    create_data already read from, the agent can analyse Drive files via the
    existing tool stack without any per-source code path.

    Returns the new File row id, or None if the file wasn't attached (no
    report context, oversize, or persistence failed — non-fatal, caller still
    returns inline content).
    """
    db = runtime_ctx.get("db")
    report = runtime_ctx.get("report")
    user = runtime_ctx.get("user")
    organization = runtime_ctx.get("organization")
    if not (db and report and user and organization):
        return None
    if not content_bytes:
        return None
    if len(content_bytes) > _ATTACH_MAX_BYTES:
        logger.info(
            "attach_drive_file_to_session: %s skipped (%.1f MB > cap)",
            filename, len(content_bytes) / (1024 * 1024),
        )
        return None

    ext = filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext not in _ATTACHABLE_BY_EXT:
        # Unknown / binary — don't litter the conversation with opaque blobs.
        return None
    resolved_mime = mime_type or _ATTACHABLE_BY_EXT[ext]

    try:
        from app.models.file import File
        from app.models.report import Report

        os.makedirs("uploads/files", exist_ok=True)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        path = f"uploads/files/{unique_filename}"
        async with aiofiles.open(path, "wb") as fh:
            await fh.write(content_bytes)

        db_file = File(
            filename=filename,
            content_type=resolved_mime,
            path=path,
            user_id=str(user.id),
            organization_id=str(organization.id),
        )
        db.add(db_file)
        await db.commit()
        await db.refresh(db_file)

        # Attach to the current report so it shows up in the same place
        # uploaded files do.
        report_q = await db.execute(select(Report).where(Report.id == str(report.id)))
        report_row = report_q.scalar_one_or_none()
        if report_row is not None:
            report_row.files.append(db_file)
            await db.commit()

        # Best-effort raw preview, same as upload path.
        try:
            from app.services.file_preview import generate_file_preview
            db_file.preview = generate_file_preview(db_file)
            db.add(db_file)
            await db.commit()
        except Exception as e:
            logger.warning("attach_drive_file_to_session: preview failed for %s: %s", filename, e)

        logger.info("attach_drive_file_to_session: attached %s as session file %s", filename, db_file.id)
        return str(db_file.id)
    except Exception as e:
        logger.warning("attach_drive_file_to_session: persistence failed for %s: %s", filename, e)
        return None


# --------------------------------------------------------------------------
# Conversation attachments (HYBRID_ATTACHMENT_TOOLS)
#
# read_file / grep_files can resolve an uploaded conversation File (linked to
# this report via report_file_association) directly by its File id — bypassing
# the Drive client — so the agent can read/grep files a user dropped into the
# chat, not just Drive files. Gated by flags.ATTACHMENT_TOOLS at the call site.
# --------------------------------------------------------------------------


async def resolve_attachment_file(
    runtime_ctx: Dict[str, Any], file_id: str,
) -> Tuple[Optional[Any], Optional[str]]:
    """Resolve a File id to an uploaded conversation attachment for this report.

    Org-scoped and (when a report is present) restricted to files linked to the
    current report via report_file_association. Fail-soft — returns (None, None)
    when the id isn't an attachment so the caller can fall through to its normal
    (Drive) path. Returns (file_row, error) on a hard error.
    """
    db = runtime_ctx.get("db")
    organization = runtime_ctx.get("organization")
    report = runtime_ctx.get("report")
    if not db or not organization or not file_id:
        return None, None
    try:
        from app.models.file import File
        from app.models.report_file_association import report_file_association

        q = select(File).where(
            File.id == str(file_id),
            File.organization_id == str(organization.id),
        )
        if report is not None:
            q = q.where(
                File.id.in_(
                    select(report_file_association.c.file_id).where(
                        report_file_association.c.report_id == str(report.id)
                    )
                )
            )
        result = await db.execute(q)
        return result.scalar_one_or_none(), None
    except Exception as e:
        logger.warning("resolve_attachment_file: lookup failed for %s: %s", file_id, e)
        return None, None


async def load_attachment_payload(file_row: Any, sheet: Optional[str] = None) -> Any:
    """Read an attachment File's bytes off disk and parse to the same payload
    shapes read_file produces: DataFrame (csv/tsv/xlsx), dict/list (json),
    str (text), or raw bytes (everything else)."""
    path = getattr(file_row, "path", None)
    filename = getattr(file_row, "filename", "") or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    async with aiofiles.open(path, "rb") as fh:
        content = await fh.read()

    if ext == "csv":
        return pd.read_csv(io.BytesIO(content))
    if ext == "tsv":
        return pd.read_csv(io.BytesIO(content), sep="\t")
    if ext in ("xlsx", "xls"):
        return pd.read_excel(io.BytesIO(content), sheet_name=sheet or 0)
    if ext == "json":
        try:
            return json.loads(content.decode("utf-8", errors="replace"))
        except Exception:
            return content.decode("utf-8", errors="replace")
    if ext in ("txt", "md", "html", "htm", "log", "csv"):
        return content.decode("utf-8", errors="replace")
    return content


def payload_to_lines(payload: Any) -> list:
    """Flatten any read_file payload into a list of text lines for grep."""
    if isinstance(payload, pd.DataFrame):
        buf = io.StringIO()
        payload.to_csv(buf, index=False)
        return buf.getvalue().splitlines()
    if isinstance(payload, (dict, list)):
        return json.dumps(payload, default=str, ensure_ascii=False, indent=2).splitlines()
    if isinstance(payload, (bytes, bytearray)):
        return bytes(payload).decode("utf-8", errors="replace").splitlines()
    return str(payload).splitlines()
