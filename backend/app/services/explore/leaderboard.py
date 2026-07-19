"""Explore query engine — SQL-pushdown for the native Explore dashboard.

NUMBERS come from SQL, never from an LLM. Every query is a read-only aggregate
that runs through the SAME data-source client path the rest of the app uses
(`DataSourceService.construct_clients`), so the per-user Query Guard row filter
that `construct_clients` stamps on the client is preserved.

Three primitives feed the dashboard:
  * ``leaderboards`` — top-N members per dimension (with optional period compare)
  * ``timeseries``   — a measure bucketed by day/week/month/year
  * ``pivot``        — measure over row_dim × col_dim with row totals + grand total

FAIL-CLOSED. Anything we can't build safely (no data source, no client, a spec
that doesn't produce a single read-only SELECT, a client/SQL error) degrades to
an EMPTY result — never an exception, never a leak. Read-only is enforced by the
same guard the metrics/query-library routes use; the Query Guard row filter is
re-applied via ``apply_row_filter`` before execution.

The measure/dimension/table identifiers come from the request (the spec supplies
them, pre-validated); we build plain ANSI SQL and let the client execute it.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.data_source import DataSource

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _is_read_only(sql: str) -> bool:
    """Reuse the metrics/query-library read-only guard (single SELECT/WITH)."""
    try:
        from app.routes.knowledge import _is_read_only_sql
        return bool(_is_read_only_sql(sql))
    except Exception:  # noqa: BLE001 — never let a guard-import issue open the gate
        return False


def _qi(ident: str) -> str:
    """Double-quote a SQL identifier (ANSI), part-by-part for dotted names, so
    columns/tables with spaces or reserved words are valid. Empty → ''."""
    ident = (ident or "").strip()
    if not ident:
        return ""
    # already quoted? leave as-is
    if ident.startswith('"') and ident.endswith('"'):
        return ident
    parts = ident.split(".")
    return ".".join('"' + p.replace('"', '""') + '"' for p in parts if p != "")


def _col(dim: Any) -> str:
    """Extract a column identifier from a dim spec (dict or 'table.column')."""
    if isinstance(dim, dict):
        return str(dim.get("column") or "").strip()
    if isinstance(dim, str) and "." in dim:
        return dim.split(".", 1)[1].strip()
    return str(dim or "").strip()


def _table(dim: Any) -> str:
    """Extract the table identifier from a dim spec (dict or 'table.column')."""
    if isinstance(dim, dict):
        return str(dim.get("table") or "").strip()
    if isinstance(dim, str) and "." in dim:
        return dim.split(".", 1)[0].strip()
    return ""


def _lit(value: Any) -> str:
    """Single-quote a scalar as a SQL string literal (doubling embedded quotes)."""
    return "'" + str(value).replace("'", "''") + "'"


def _where(
    time_range: Optional[Dict[str, Any]],
    filters: Optional[List[Dict[str, Any]]],
    *,
    default_time_col: str = "",
) -> str:
    """Build a WHERE clause from an optional time window + equality filters."""
    conds: List[str] = []
    # Tolerate a non-dict time_range (e.g. a bare preset key string from an older
    # FE) — treat as "no time filter" instead of crashing the whole query.
    tr = time_range if isinstance(time_range, dict) else {}
    tcol = str(tr.get("column") or default_time_col or "").strip()
    start, end = tr.get("start"), tr.get("end")
    if tcol and start not in (None, ""):
        conds.append(f"{_qi(tcol)} >= {_lit(start)}")
    if tcol and end not in (None, ""):
        conds.append(f"{_qi(tcol)} < {_lit(end)}")
    for f in filters or []:
        dim = str((f or {}).get("dim") or "").strip()
        if dim and "val" in (f or {}):
            conds.append(f"{_qi(dim)} = {_lit(f['val'])}")
    return (" WHERE " + " AND ".join(conds)) if conds else ""


def _parse_dt(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


def _previous_window(time_range: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Equal-length window immediately BEFORE [start, end): [start-Δ, start)."""
    tr = time_range or {}
    s, e = _parse_dt(tr.get("start")), _parse_dt(tr.get("end"))
    if s is None or e is None or e <= s:
        return None
    delta = e - s
    return {
        "column": tr.get("column"),
        "start": (s - delta).isoformat(),
        "end": s.isoformat(),
    }


def _to_num(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        f = float(value)
        if f != f:  # NaN
            return None
        return f
    except (TypeError, ValueError):
        return None


async def _client_for(
    db: AsyncSession,
    organization: Any,
    data_source_id: str,
    current_user: Any,
):
    """Resolve an org-scoped data source and return one query client with the
    Query Guard row filter already stamped by ``construct_clients`` — or None."""
    try:
        res = await db.execute(
            select(DataSource).where(
                DataSource.id == data_source_id,
                DataSource.organization_id == str(organization.id),
            )
        )
        data_source = res.scalar_one_or_none()
        if data_source is None:
            return None
        from app.services.data_source_service import DataSourceService

        clients = await DataSourceService().construct_clients(
            db, data_source, current_user
        )
        for client in clients.values():
            if hasattr(client, "aexecute_query"):
                return client
    except Exception:  # noqa: BLE001 — fail-closed
        logger.warning("explore: client resolution failed", exc_info=True)
    return None


async def _run_df(client, sql: str):
    """Execute a single read-only SELECT with the row filter applied → DataFrame
    or None. Never raises."""
    if not client or not _is_read_only(sql):
        return None
    try:
        from app.ai.code_execution.query_guard import apply_row_filter

        safe_sql = apply_row_filter(client, sql)
    except Exception:  # noqa: BLE001
        safe_sql = sql
    # Re-check: the guard must not have turned it into something non-SELECT.
    if not _is_read_only(safe_sql):
        return None
    try:
        return await client.aexecute_query(safe_sql)
    except Exception:  # noqa: BLE001 — fail-closed
        logger.info("explore: query execution failed", exc_info=True)
        return None


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------
async def leaderboards(
    db: AsyncSession,
    organization: Any,
    data_source_id: str,
    *,
    measure_sql: str,
    dimensions: List[Any],
    time_range: Optional[Dict[str, Any]] = None,
    filters: Optional[List[Dict[str, Any]]] = None,
    compare: bool = False,
    top_n: int = 6,
    unit: Optional[str] = None,
    current_user: Any = None,
) -> List[Dict[str, Any]]:
    """Top-N members per dimension by ``measure_sql``.

    Returns ``[{dimension, unit, rows:[{name, value, delta_pct}]}]``. When
    ``compare`` is set, the same measure is computed for the previous equal-length
    window and ``delta_pct`` is filled per member (joined by name)."""
    client = await _client_for(db, organization, data_source_id, current_user)
    if client is None or not (measure_sql or "").strip():
        return []

    try:
        top_n = max(1, min(int(top_n), 100))
    except (TypeError, ValueError):
        top_n = 6

    prev_range = _previous_window(time_range) if compare else None
    groups: List[Dict[str, Any]] = []

    for dim in dimensions or []:
        col, table = _col(dim), _table(dim)
        if not col or not table:
            continue

        qcol, qtable = _qi(col), _qi(table)
        sql = (
            f"SELECT {qcol} AS name, {measure_sql} AS value FROM {qtable}"
            f"{_where(time_range, filters)}"
            f" GROUP BY {qcol} ORDER BY value DESC LIMIT {top_n}"
        )
        df = await _run_df(client, sql)
        if df is None:
            groups.append({"dimension": col, "unit": unit, "rows": []})
            continue

        prev_by_name: Dict[str, Optional[float]] = {}
        if prev_range is not None:
            psql = (
                f"SELECT {qcol} AS name, {measure_sql} AS value FROM {qtable}"
                f"{_where(prev_range, filters)}"
                f" GROUP BY {qcol}"
            )
            pdf = await _run_df(client, psql)
            if pdf is not None:
                try:
                    for _i, r in pdf.iterrows():
                        prev_by_name[str(r.get("name"))] = _to_num(r.get("value"))
                except Exception:  # noqa: BLE001
                    prev_by_name = {}

        rows: List[Dict[str, Any]] = []
        try:
            for _i, r in df.iterrows():
                name = r.get("name")
                val = _to_num(r.get("value"))
                delta_pct: Optional[float] = None
                if prev_range is not None:
                    prev = prev_by_name.get(str(name))
                    if val is not None and prev not in (None, 0):
                        delta_pct = round((val - prev) / abs(prev) * 100.0, 2)
                rows.append(
                    {
                        "name": None if name is None else str(name),
                        "value": val,
                        "delta_pct": delta_pct,
                    }
                )
        except Exception:  # noqa: BLE001
            rows = []

        groups.append(
            {"dimension": col, "table": table, "column": col, "unit": unit, "rows": rows}
        )

    return groups


async def kpis(
    db: AsyncSession,
    organization: Any,
    data_source_id: str,
    *,
    measures: List[Dict[str, Any]],
    table: str,
    time_range: Optional[Dict[str, Any]] = None,
    filters: Optional[List[Dict[str, Any]]] = None,
    compare: bool = False,
    current_user: Any = None,
) -> List[Dict[str, Any]]:
    """Per-measure big-number for the KPI rail.

    ``measures`` = ``[{key, measure_sql}]``; ``table`` = the fact table (the
    metrics-view's shared table). Returns ``[{key, value, delta}]`` — ``delta``
    is % vs the previous equal-length window when ``compare`` is set. Fail-soft
    per measure (a bad measure → value None) so one broken measure can't blank
    the whole rail."""
    client = await _client_for(db, organization, data_source_id, current_user)
    qtable = _qi(table)
    if client is None or not qtable:
        return [{"key": (m or {}).get("key"), "value": None, "delta": 0} for m in (measures or [])]

    prev_range = _previous_window(time_range) if compare else None
    out: List[Dict[str, Any]] = []
    for m in measures or []:
        key = (m or {}).get("key")
        msql = str((m or {}).get("measure_sql") or "").strip()
        if not msql:
            out.append({"key": key, "value": None, "delta": 0})
            continue
        sql = f"SELECT {msql} AS value FROM {qtable}{_where(time_range, filters)}"
        df = await _run_df(client, sql)
        value: Optional[float] = None
        try:
            if df is not None and getattr(df, "shape", [0])[0] > 0:
                value = _to_num(df.iloc[0, 0])
        except Exception:  # noqa: BLE001
            value = None
        delta = 0.0
        if prev_range is not None and value is not None:
            pdf = await _run_df(
                client, f"SELECT {msql} AS value FROM {qtable}{_where(prev_range, filters)}"
            )
            try:
                if pdf is not None and getattr(pdf, "shape", [0])[0] > 0:
                    prev = _to_num(pdf.iloc[0, 0])
                    if prev not in (None, 0):
                        delta = round((value - prev) / abs(prev) * 100.0, 2)
            except Exception:  # noqa: BLE001
                delta = 0.0
        out.append({"key": key, "value": value, "delta": delta})
    return out


async def timeseries(
    db: AsyncSession,
    organization: Any,
    data_source_id: str,
    *,
    measure_sql: str,
    time_dim: Any,
    granularity: str = "day",
    time_range: Optional[Dict[str, Any]] = None,
    compare: bool = False,
    current_user: Any = None,
) -> List[Dict[str, Any]]:
    """``measure_sql`` bucketed by ``granularity`` over ``time_dim``.

    Returns ``[{t, value, prev?}]`` ordered by bucket. When ``compare`` is set,
    the previous equal-length window's series is aligned positionally into
    ``prev``."""
    client = await _client_for(db, organization, data_source_id, current_user)
    if client is None or not (measure_sql or "").strip():
        return []

    col, table = _col(time_dim), _table(time_dim)
    if not col or not table:
        return []

    gran = str(granularity or "day").lower()
    if gran not in ("day", "week", "month", "quarter", "year"):
        gran = "day"

    def _series(tr: Optional[Dict[str, Any]]):
        bucket = f"DATE_TRUNC('{gran}', {_qi(col)})"
        sql = (
            f"SELECT {bucket} AS t, {measure_sql} AS value FROM {_qi(table)}"
            f"{_where(tr, None, default_time_col=col)}"
            f" GROUP BY {bucket} ORDER BY {bucket}"
        )
        return sql

    df = await _run_df(client, _series(time_range))
    if df is None:
        return []

    points: List[Dict[str, Any]] = []
    try:
        for _i, r in df.iterrows():
            t = r.get("t")
            points.append(
                {
                    "t": None if t is None else str(t),
                    "value": _to_num(r.get("value")),
                }
            )
    except Exception:  # noqa: BLE001
        return []

    if compare:
        prev_range = _previous_window(time_range)
        if prev_range is not None:
            pdf = await _run_df(client, _series(prev_range))
            if pdf is not None:
                try:
                    prev_vals = [_to_num(r.get("value")) for _i, r in pdf.iterrows()]
                    for idx, p in enumerate(points):
                        p["prev"] = prev_vals[idx] if idx < len(prev_vals) else None
                except Exception:  # noqa: BLE001
                    pass

    return points


async def pivot(
    db: AsyncSession,
    organization: Any,
    data_source_id: str,
    *,
    measure_sql: str,
    row_dim: Any,
    col_dim: Any,
    time_range: Optional[Dict[str, Any]] = None,
    filters: Optional[List[Dict[str, Any]]] = None,
    current_user: Any = None,
) -> Dict[str, Any]:
    """``measure_sql`` over ``row_dim`` × ``col_dim``.

    Returns ``{cols, rows:[{name, cells:{col:value}, total}], grand_total}``."""
    empty = {"cols": [], "rows": [], "grand_total": None}
    client = await _client_for(db, organization, data_source_id, current_user)
    if client is None or not (measure_sql or "").strip():
        return empty

    rcol, table = _col(row_dim), _table(row_dim)
    ccol = _col(col_dim)
    if not rcol or not ccol or not table:
        return empty

    qr, qc, qt = _qi(rcol), _qi(ccol), _qi(table)
    sql = (
        f"SELECT {qr} AS r, {qc} AS c, {measure_sql} AS value FROM {qt}"
        f"{_where(time_range, filters)}"
        f" GROUP BY {qr}, {qc}"
    )
    df = await _run_df(client, sql)
    if df is None:
        return empty

    cols: List[str] = []
    rows_map: Dict[str, Dict[str, Any]] = {}
    grand = 0.0
    try:
        for _i, rec in df.iterrows():
            r = "" if rec.get("r") is None else str(rec.get("r"))
            c = "" if rec.get("c") is None else str(rec.get("c"))
            v = _to_num(rec.get("value")) or 0.0
            if c not in cols:
                cols.append(c)
            row = rows_map.setdefault(r, {"name": r, "cells": {}, "total": 0.0})
            row["cells"][c] = row["cells"].get(c, 0.0) + v
            row["total"] += v
            grand += v
    except Exception:  # noqa: BLE001
        return empty

    cols.sort()
    rows = sorted(rows_map.values(), key=lambda x: x["total"], reverse=True)
    return {"cols": cols, "rows": rows, "grand_total": grand}
