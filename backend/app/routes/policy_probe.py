"""Rill P4 — admin "view as user" policy probe.

Lets an admin run a READ-ONLY probe against a guarded data source AS IF a
chosen user, resolved through the SAME fail-closed Query Guard row filter
used at live-query time (`app.ai.code_execution.query_guard`). Verifies a
row/column policy before go-live without impersonating anyone anywhere else
in the app — this endpoint only ever runs a bounded SELECT and returns rows,
it never mutates state.

Gated on `flags.VIEW_AS` — 404 when OFF. Admin-only (`manage_connections`,
the same permission that gates connector configuration elsewhere).
"""
import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.core.permissions_decorator import requires_permission
from app.errors import AppError, ErrorCode
from app.models.user import User
from app.models.organization import Organization
from app.models.data_source import DataSource
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/policy", tags=["policy-probe"])

_PROBE_ROW_CAP = 5

# Guarded client classes + their default probe table (mirrors query_guard's
# _POLICY_BY_TYPE — kept as a local, minimal lookup so this route doesn't
# need to reach into query_guard's private policy table for UI wiring).
_DEFAULT_PROBE_TABLE = {
    "OpenProjectClient": "work_packages",
    "OpenprojectClient": "work_packages",
    "GlpiClient": "tickets",
    "GLPIClient": "tickets",
}


class ViewAsRequest(BaseModel):
    data_source_id: str
    as_user_email: str
    sql: str | None = None


class ViewAsResult(BaseModel):
    ok: bool
    applied_filter: dict
    row_count: int = 0
    sample_rows: list[list] = []
    columns: list[str] = []
    blocked: bool = False
    error: str | None = None


def _jsonable(v):
    try:
        import pandas as _pd
        if v is None or (isinstance(v, float) and v != v):
            return None
        if _pd.isna(v):
            return None
    except Exception:
        pass
    if hasattr(v, "item"):
        try:
            return v.item()
        except Exception:
            pass
    return v if isinstance(v, (str, int, float, bool)) or v is None else str(v)


@router.post("/view-as", response_model=ViewAsResult)
@requires_permission("manage_connections")  # Admin-only, same gate as connector config.
async def view_as_user(
    payload: ViewAsRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Probe a guarded data source's row filter for an arbitrary user email.

    Never mutates. Fails closed (zero rows / `blocked:true`) on any ambiguity:
    unknown identity, unparseable SQL, ungrounded connector, or an execution
    error all come back as a safe empty result rather than raising.
    """
    if not flags.VIEW_AS:
        raise AppError.not_found("policy_probe.not_found", "Not found")

    ds_res = await db.execute(
        select(DataSource)
        .where(
            DataSource.id == payload.data_source_id,
            DataSource.organization_id == organization.id,
        )
        .options(selectinload(DataSource.connections))
    )
    data_source = ds_res.scalar_one_or_none()
    if data_source is None:
        raise AppError.not_found(ErrorCode.DATA_SOURCE_NOT_FOUND, "Data source not found")

    as_user_email = (payload.as_user_email or "").strip()
    if not as_user_email:
        return ViewAsResult(ok=False, applied_filter={}, blocked=True, error="as_user_email is required")

    # Local imports (mirrors the rest of the codebase's pattern of local-
    # importing query-guard/read-only-sql helpers into route handlers).
    from app.ai.code_execution.query_guard import (
        resolve_row_filter_for_user,
        apply_row_filter,
    )
    from app.routes.knowledge import _is_read_only_sql

    try:
        client = data_source.get_client()
    except Exception as e:  # noqa: BLE001 — surface as a probe result, not a 500
        return ViewAsResult(ok=False, applied_filter={}, blocked=True, error=f"could not build client: {e}")

    client_name = type(client).__name__
    if client_name not in _DEFAULT_PROBE_TABLE:
        return ViewAsResult(
            ok=False, applied_filter={}, blocked=True,
            error=f"data source is not a guarded connector ({client_name})",
        )

    conn = data_source._find_connection()

    try:
        applied_filter = await resolve_row_filter_for_user(
            db, data_source, conn, as_user_email=as_user_email
        )
    except Exception as e:  # noqa: BLE001
        return ViewAsResult(ok=False, applied_filter={}, blocked=True, error=f"filter resolution failed: {e}")

    sql = (payload.sql or "").strip()
    if not sql:
        sql = f"SELECT * FROM {_DEFAULT_PROBE_TABLE[client_name]} LIMIT {_PROBE_ROW_CAP}"
    else:
        if not _is_read_only_sql(sql):
            return ViewAsResult(
                ok=False, applied_filter=applied_filter, blocked=True,
                error="only a single read-only SELECT/WITH statement is allowed",
            )
        low = sql.rstrip().rstrip(";").lower()
        if " limit " not in f" {low} ":
            sql = f"SELECT * FROM ({sql.rstrip().rstrip(';')}) AS _probe LIMIT {_PROBE_ROW_CAP}"

    try:
        client._bow_row_filter = applied_filter
        rewritten = apply_row_filter(client, sql)
    except Exception as e:  # noqa: BLE001
        return ViewAsResult(ok=False, applied_filter=applied_filter, blocked=True, error=f"filter apply failed: {e}")

    try:
        df = await client.aexecute_query(rewritten)
    except Exception as e:  # noqa: BLE001
        return ViewAsResult(ok=False, applied_filter=applied_filter, blocked=True, error=str(e))

    try:
        columns = [str(c) for c in list(df.columns)]
        row_count = int(len(df))
        rows: list[list] = []
        for _idx, row in df.head(_PROBE_ROW_CAP).iterrows():
            rows.append([_jsonable(v) for v in row.tolist()])
        blocked = row_count == 0 and not applied_filter.get("user_value")
        return ViewAsResult(
            ok=True,
            applied_filter=applied_filter,
            row_count=row_count,
            sample_rows=rows,
            columns=columns,
            blocked=bool(blocked),
        )
    except Exception as e:  # noqa: BLE001
        return ViewAsResult(ok=False, applied_filter=applied_filter, blocked=True, error=f"failed to serialize result: {e}")
