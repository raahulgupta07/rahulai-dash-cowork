"""Read-only source resolver — normalized catalog of everything queryable.

Dormant capability (Track B "sources"). Nothing calls this yet; the P5 picker
will, gated on ``flags.SOURCE_RESOLVER``. This module is a pure library:

  * It NEVER imports or gates on ``hybrid_flags`` — the caller owns the gate.
  * It NEVER raises. Each sub-enumeration is independently try/except'd; on any
    error that part contributes ``[]``. Total failure returns ``[]``.
  * It changes no state — read-only enumeration only.

Normalized shape (one dict per queryable source)::

    {
        "id": str,
        "kind": "data_source" | "file",
        "name": str,
        "description": str | None,
        "source_type": str,        # connector kind/type, or "file"
        "table_count": int | None, # None for files
        "scope": str,              # "org" | "user" | "report" | "project"
    }
"""
from __future__ import annotations

from typing import Any, Optional


async def resolve_sources(
    *,
    db,
    organization,
    user=None,
    report=None,
    project_id=None,
    limit: int = 200,
) -> list[dict]:
    """Enumerate everything the lead agent could query into one catalog.

    Args:
        db: async SQLAlchemy session.
        organization: Organization ORM object (must expose ``.id``).
        user: optional current User (used for data-source access control).
        report: optional Report ORM object or id (its attached files).
        project_id: optional project id (its attached files).
        limit: hard cap on the number of returned entries.

    Returns:
        A deduped, capped list of normalized source dicts. Never raises.
    """
    results: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def _add(entry: Optional[dict]) -> None:
        if not entry:
            return
        key = (entry.get("kind"), str(entry.get("id")))
        if key in seen:
            return
        seen.add(key)
        results.append(entry)

    # (a) Active/available data sources (warehouse + BI connectors + uploads) ----
    try:
        for entry in await _enumerate_data_sources(db, organization, user):
            _add(entry)
    except Exception:
        pass

    # (b) Files attached to the report -----------------------------------------
    try:
        for entry in await _enumerate_report_files(db, report):
            _add(entry)
    except Exception:
        pass

    # (b) Files attached to the project ----------------------------------------
    try:
        for entry in await _enumerate_project_files(db, project_id):
            _add(entry)
    except Exception:
        pass

    if limit is not None and limit >= 0:
        return results[:limit]
    return results


async def _enumerate_data_sources(db, organization, user) -> list[dict]:
    """Reuse ``DataSourceService.get_active_data_sources`` and normalize.

    Same access-control / readiness path the ``/data_sources/active`` route
    uses. ``include_unconnected=True`` so the catalog is complete (the picker
    can still surface a "connect me" source the agent could target).
    """
    from app.services.data_source_service import DataSourceService

    items = await DataSourceService().get_active_data_sources(
        db, organization, user, include_unconnected=True
    )

    out: list[dict] = []
    for it in items or []:
        try:
            # connector_kind is set only for the 4 real BI connectors; type is the
            # backing connection type (postgresql/bigquery/spreadsheet/...).
            source_type = getattr(it, "connector_kind", None) or getattr(it, "type", None)
            tc = getattr(it, "table_count", None)
            out.append(
                {
                    "id": str(it.id),
                    "kind": "data_source",
                    "name": it.name,
                    "description": getattr(it, "description", None),
                    "source_type": source_type,
                    "table_count": int(tc) if isinstance(tc, int) else None,
                    # The list schema exposes no per-user private flag; data-source
                    # visibility is already resolved above, so treat catalog
                    # entries as org-scoped (admin-only governance entries aside).
                    "scope": "user" if getattr(it, "admin_only", False) else "org",
                }
            )
        except Exception:
            continue
    return out


async def _enumerate_report_files(db, report) -> list[dict]:
    """Files linked via ``report_file_association`` (deleted_at IS NULL)."""
    if report is None:
        return []
    report_id = getattr(report, "id", report)
    if report_id is None:
        return []

    from sqlalchemy import select
    from app.models.file import File
    from app.models.report_file_association import report_file_association

    stmt = (
        select(File)
        .join(report_file_association, report_file_association.c.file_id == File.id)
        .where(
            report_file_association.c.report_id == str(report_id),
            File.deleted_at.is_(None),
        )
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [_normalize_file(f, "report") for f in rows]


async def _enumerate_project_files(db, project_id) -> list[dict]:
    """Files linked via ``project_file_association`` (deleted_at IS NULL)."""
    if not project_id:
        return []

    from sqlalchemy import select
    from app.models.file import File
    from app.models.project_file_association import project_file_association

    stmt = (
        select(File)
        .join(project_file_association, project_file_association.c.file_id == File.id)
        .where(
            project_file_association.c.project_id == str(project_id),
            File.deleted_at.is_(None),
        )
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [_normalize_file(f, "project") for f in rows]


def _normalize_file(f: Any, scope: str) -> dict:
    """Normalize a File ORM row. ``.description`` may touch lazy relations, so
    it is guarded and falls back to the filename."""
    try:
        description = f.description
    except Exception:
        description = getattr(f, "filename", None)
    return {
        "id": str(f.id),
        "kind": "file",
        "name": getattr(f, "filename", None),
        "description": description,
        "source_type": "file",
        "table_count": None,
        "scope": scope,
    }
