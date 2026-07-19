"""Deterministic Explore (metrics_view) dashboard builder — NO LLM / NO planner.

User-triggered, reliable entry point for the Rill-style Explore dashboard
(HYBRID_METRICS_VIEW / HYBRID_EXPLORE_UI). Given a report, it resolves the
report's first linked data source, reads that source's ACTIVE table schema, and
DETERMINISTICALLY builds a metrics_view spec (schema-derived BARE aggregate
measures + low-cardinality dimensions + a time dim) — then attaches it to a
page Artifact as ``content["metrics_view"]`` so ``ExploreDashboard.vue`` renders.

Because the spec is derived from the schema (not an LLM), this works on ANY
SQL-lane source and never dead-ends on planner ambiguity. The Explore query
engine runs ``SELECT <dim> AS name, <measure_sql> AS value FROM <table> GROUP BY
<dim>`` — so ``measure_sql`` MUST be a BARE aggregate expression (``COUNT(*)``,
``SUM("Amount")``). Only ``measure_sql`` pre-quotes column names (it's an
expression); dimensions/time_dim carry RAW column names (the engine quotes them).

Gated on ``flags.METRICS_VIEW`` → 404 when off (route existence not leaked).
Mounted on the report router; main.py registers this router (do NOT edit here).

  POST /api/reports/{report_id}/explore/generate  → {artifact_id, spec}
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.core.auth import current_user
from app.dependencies import get_async_db, get_current_organization
from app.models.artifact import Artifact
from app.models.datasource_table import DataSourceTable
from app.models.organization import Organization
from app.models.report import Report
from app.models.user import User
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

# Mirror the sibling report routers (report_slides.py): NO prefix on the router,
# main.py mounts the report routers under /api. Paths declared with the full
# /reports/... so the endpoint resolves to /api/reports/{id}/explore/generate.
router = APIRouter(tags=["explore-generate"])


# --------------------------------------------------------------------------- #
# Schema heuristics — all pure/deterministic.
# --------------------------------------------------------------------------- #

_NUMERIC_HINTS = ("int", "float", "numeric", "double", "decimal", "real", "money")
_TEXT_HINTS = ("text", "string", "varchar", "char", "object", "category", "bool")
_TIME_HINTS = ("date", "datetime", "timestamp", "time")

# Dimension names that ARE good low-cardinality dimensions even though they may
# contain a skip-word — keep these (matched case-insensitively as a substring).
_DIM_KEEP = (
    "channel", "type", "status", "outcome", "gender", "category", "region",
    "segment", "brand", "state", "country", "city", "tier", "grade", "stage",
    "priority", "source", "department", "team", "product", "plan", "method",
)
# Column-name fragments that make a text column a BAD dimension (id/date/free-text).
_DIM_SKIP = ("id", "date", "time", "email", "name", "uuid", "guid", "url", "description", "note", "comment")


def _dtype_of(col: dict) -> str:
    """Best-effort dtype string from a schema column dict (dtype|type|data_type)."""
    for k in ("dtype", "type", "data_type", "sqltype"):
        v = col.get(k)
        if v:
            return str(v).lower()
    return ""


def _is_numeric(dtype: str) -> bool:
    return any(h in dtype for h in _NUMERIC_HINTS)


def _is_text(dtype: str) -> bool:
    return dtype == "" or any(h in dtype for h in _TEXT_HINTS)


def _is_time(dtype: str, name_l: str) -> bool:
    return any(h in dtype for h in _TIME_HINTS) or "date" in name_l or "time" in name_l


def _looks_like_id(name_l: str) -> bool:
    return name_l == "id" or name_l.endswith("_id") or name_l.endswith("id") or "uuid" in name_l or "guid" in name_l


def _keep_word(name_l: str) -> bool:
    return any(k in name_l for k in _DIM_KEEP)


def _bad_dim(name_l: str) -> bool:
    # A dim is bad if it contains a skip fragment AND is not a whitelisted keep-word.
    if _keep_word(name_l):
        return False
    return any(s in name_l for s in _DIM_SKIP)


def _extract_columns(table: DataSourceTable) -> list[dict]:
    """Return columns as a list of {name, dtype} dicts.

    Prefers the legacy ``columns`` JSON list on the DataSourceTable; falls back
    to the ConnectionTable schema (new architecture) via to_prompt_table().
    """
    raw = table.columns
    if isinstance(raw, list) and raw:
        out = []
        for c in raw:
            if isinstance(c, dict) and c.get("name"):
                out.append({"name": str(c["name"]), "dtype": _dtype_of(c)})
        if out:
            return out
    # Fallback: ConnectionTable-backed schema.
    try:
        pt = table.to_prompt_table()
        return [
            {"name": str(col.name), "dtype": str(getattr(col, "dtype", "") or "").lower()}
            for col in (pt.columns or []) if getattr(col, "name", None)
        ]
    except Exception:  # noqa: BLE001
        return []


def _build_spec(*, report: Report, ds_id: str, table_name: str, columns: list[dict]) -> dict:
    """Deterministically build the metrics_view spec from the schema."""
    measures: list[dict] = [{
        "key": "Total records",
        "name": "Total records",
        "label": "Total records",
        "measure_sql": "COUNT(*)",
    }]
    dimensions: list[dict] = []
    time_dim: Optional[dict] = None

    numeric_added = 0
    # First pass: numeric measures (up to 3) + time dim + dimension candidates.
    dim_preferred: list[str] = []   # keep-word text cols (best dims)
    dim_other: list[str] = []       # other plausible text cols

    for col in columns:
        name = col["name"]
        name_l = name.lower()
        dtype = col["dtype"]

        # time dim — first date/time column wins.
        if time_dim is None and _is_time(dtype, name_l):
            time_dim = {"table": table_name, "column": name}
            continue

        # numeric measures — SUM of up to 3 numeric, non-id columns.
        if _is_numeric(dtype) and not _looks_like_id(name_l):
            if numeric_added < 3:
                measures.append({
                    "key": name,
                    "name": name,
                    "label": name,
                    # measure_sql is an EXPRESSION → column MUST be double-quoted
                    # (handles spaces). Dimensions/time_dim pass raw names.
                    "measure_sql": f'SUM("{name}")',
                })
                numeric_added += 1
            continue

        # dimension candidates — text/unknown, not an id, not date/free-text.
        if _is_text(dtype) and not _looks_like_id(name_l) and not _bad_dim(name_l):
            if _keep_word(name_l):
                dim_preferred.append(name)
            else:
                dim_other.append(name)

    for name in (dim_preferred + dim_other)[:6]:
        dimensions.append({"table": table_name, "column": name})

    return {
        "version": 1,
        "kind": "metrics_view",
        "title": f"{(report.title or 'Report').strip()} — Explore",
        "data_source_id": ds_id,
        "measures": measures,
        "dimensions": dimensions,
        "time_dim": time_dim,
        "default_compare": "previous_period",
        "governed": False,
    }


@router.post("/reports/{report_id}/explore/generate")
async def generate_explore_dashboard(
    report_id: str,
    current_user: User = Depends(current_user),
    organization: Organization = Depends(get_current_organization),
    db: AsyncSession = Depends(get_async_db),
):
    """Deterministically build a metrics_view Explore dashboard for a report.

    Resolves the report's first linked data source, reads its ACTIVE table
    schema, builds the spec, and attaches it to a new page Artifact. Fail-soft:
    any error returns a clean 400/500 JSON (never a stack trace)."""
    if not flags.METRICS_VIEW:
        raise HTTPException(status_code=404, detail="Not found")

    try:
        # 1. Load the report org-scoped.
        result = await db.execute(
            select(Report).where(
                Report.id == report_id,
                Report.organization_id == organization.id,
                Report.deleted_at.is_(None),
            )
        )
        report = result.scalar_one_or_none()
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        # 2. Resolve the report's data source (first linked). data_sources is
        #    selectin-loaded on the Report.
        ds_list = list(report.data_sources or [])
        if not ds_list:
            raise HTTPException(
                status_code=400,
                detail="This report has no linked data source — connect one first.",
            )
        ds = ds_list[0]
        ds_id = str(ds.id)

        # 3. Read the data source's ACTIVE table (FK column is datasource_id).
        tbl_res = await db.execute(
            select(DataSourceTable).where(
                DataSourceTable.datasource_id == ds_id,
                DataSourceTable.is_active.is_(True),
            )
        )
        table = tbl_res.scalars().first()
        if table is None:
            raise HTTPException(
                status_code=400,
                detail="This data source has no active table yet — sync/activate one first.",
            )
        columns = _extract_columns(table)
        if not columns:
            raise HTTPException(
                status_code=400,
                detail="Could not read the table schema (no columns) — try re-syncing the source.",
            )

        # 4. Build the spec deterministically from the schema.
        spec = _build_spec(
            report=report, ds_id=ds_id, table_name=table.name, columns=columns,
        )

        # 5. Create a page Artifact carrying the spec (mirrors report_slides
        #    _generate_artifact linkage: report_id + user_id + organization_id +
        #    mode='page' + status='completed').
        artifact = Artifact(
            report_id=str(report.id),
            user_id=str(current_user.id),
            organization_id=str(organization.id),
            title=spec["title"],
            mode="explore",
            content={"metrics_view": spec},
            status="completed",
        )
        db.add(artifact)
        # content is a JSON column set via in-place dict — flag it modified so
        # the ORM persists the nested structure.
        flag_modified(artifact, "content")
        await db.commit()
        await db.refresh(artifact)

        return {"artifact_id": str(artifact.id), "spec": spec}

    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001 — never leak a stack trace.
        logger.warning("explore/generate failed for report %s: %s", report_id, e, exc_info=True)
        try:
            await db.rollback()
        except Exception:  # noqa: BLE001
            pass
        raise HTTPException(status_code=500, detail="Failed to build the Explore dashboard.")
