"""Explore dashboard data API (read-only, SQL-pushdown).

Powers the native Explore workbench (KPI rail + dimension leaderboards +
timeseries + pivot + period compare). NUMBERS come from SQL pushdown through the
normal data-source client path — never from an LLM — and the per-user Query Guard
row filter that ``construct_clients`` applies is preserved.

All endpoints are gated on the master ``flags.METRICS_VIEW`` flag (404 when off),
org-scoped, and read-only. They FAIL-SOFT: a bad/unsafe spec returns an empty
payload rather than a 500.

Router mounts its own ``/api/explore`` prefix (matches sibling routers
knowledge.py / intelligence.py which carry their full ``/api/...`` prefix in the
file). main.py includes it with no extra prefix.
"""
from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import current_user
from app.dependencies import get_async_db, get_current_organization
from app.errors.app_error import AppError
from app.models.organization import Organization
from app.models.user import User
from app.services.explore import leaderboard as _lb
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/explore", tags=["explore"])


def _require_flag() -> None:
    """404 (not 403) when the Explore/Metrics-view feature is off."""
    if not flags.METRICS_VIEW:
        raise AppError.not_found("explore.disabled", "Not found")


# --- request models ---------------------------------------------------------
class DimRef(BaseModel):
    table: str
    column: str


class TimeRange(BaseModel):
    column: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None


class FilterSpec(BaseModel):
    # Accept both the engine shape {dim,val} and the FE shape {table,column,value}.
    dim: Optional[str] = None
    val: Optional[str] = None
    table: Optional[str] = None
    column: Optional[str] = None
    value: Optional[str] = None


def _norm_filters(filters: List["FilterSpec"]) -> List[dict]:
    """Normalise mixed filter shapes to the engine's {dim, val}."""
    out: List[dict] = []
    for f in filters or []:
        dim = f.dim or f.column
        val = f.val if f.val is not None else f.value
        if dim and val is not None:
            out.append({"dim": dim, "val": val})
    return out


class LeaderboardsReq(BaseModel):
    data_source_id: str
    measure: Optional[str] = None
    measure_sql: str
    dimensions: List[DimRef] = []
    time_range: Optional[TimeRange] = None
    compare: bool = False
    filters: List[FilterSpec] = []
    top_n: int = 6


class TimeseriesReq(BaseModel):
    data_source_id: str
    measure_sql: str
    time_dim: DimRef
    granularity: str = "day"
    time_range: Optional[TimeRange] = None
    compare: bool = False


class PivotReq(BaseModel):
    data_source_id: str
    measure_sql: str
    row_dim: DimRef
    col_dim: DimRef
    time_range: Optional[TimeRange] = None
    filters: List[FilterSpec] = []


# --- endpoints --------------------------------------------------------------
@router.post("/leaderboards")
async def explore_leaderboards(
    payload: LeaderboardsReq,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    try:
        groups = await _lb.leaderboards(
            db,
            organization,
            payload.data_source_id,
            measure_sql=payload.measure_sql,
            dimensions=[d.model_dump() for d in payload.dimensions],
            time_range=payload.time_range.model_dump() if payload.time_range else None,
            filters=_norm_filters(payload.filters),
            compare=payload.compare,
            top_n=payload.top_n,
            unit=payload.measure,
            current_user=current_user,
        )
    except Exception:  # noqa: BLE001 — fail-soft, never 500 on a bad spec
        logger.warning("explore/leaderboards failed", exc_info=True)
        groups = []
    return {"measure": payload.measure, "groups": groups}


class MeasureRef(BaseModel):
    key: Optional[str] = None
    measure_sql: str


class KpisReq(BaseModel):
    data_source_id: str
    measures: List[MeasureRef] = []
    table: str
    time_range: Optional[TimeRange] = None
    compare: bool = False
    filters: List[FilterSpec] = []


@router.post("/kpis")
async def explore_kpis(
    payload: KpisReq,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    try:
        rows = await _lb.kpis(
            db,
            organization,
            payload.data_source_id,
            measures=[m.model_dump() for m in payload.measures],
            table=payload.table,
            time_range=payload.time_range.model_dump() if payload.time_range else None,
            filters=_norm_filters(payload.filters),
            compare=payload.compare,
            current_user=current_user,
        )
    except Exception:  # noqa: BLE001
        logger.warning("explore/kpis failed", exc_info=True)
        rows = []
    return {"kpis": rows}


@router.post("/timeseries")
async def explore_timeseries(
    payload: TimeseriesReq,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    try:
        points = await _lb.timeseries(
            db,
            organization,
            payload.data_source_id,
            measure_sql=payload.measure_sql,
            time_dim=payload.time_dim.model_dump(),
            granularity=payload.granularity,
            time_range=payload.time_range.model_dump() if payload.time_range else None,
            compare=payload.compare,
            current_user=current_user,
        )
    except Exception:  # noqa: BLE001
        logger.warning("explore/timeseries failed", exc_info=True)
        points = []
    return {"points": points}


@router.post("/pivot")
async def explore_pivot(
    payload: PivotReq,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    try:
        result = await _lb.pivot(
            db,
            organization,
            payload.data_source_id,
            measure_sql=payload.measure_sql,
            row_dim=payload.row_dim.model_dump(),
            col_dim=payload.col_dim.model_dump(),
            time_range=payload.time_range.model_dump() if payload.time_range else None,
            filters=_norm_filters(payload.filters),
            current_user=current_user,
        )
    except Exception:  # noqa: BLE001
        logger.warning("explore/pivot failed", exc_info=True)
        result = {"cols": [], "rows": [], "grand_total": None}
    return {"cols": result.get("cols", []), "rows": result.get("rows", []),
            "grand_total": result.get("grand_total")}
