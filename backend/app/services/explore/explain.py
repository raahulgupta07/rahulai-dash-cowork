"""Explain (E) — driver attribution for a measure's change.

Given a measure (an aggregate SQL expression) and two time windows, decompose the
measure's CHANGE by dimension into ranked movers, then make ONE cheap LLM call to
turn the numbers into a single business-implication sentence.

Design (mirrors sense_maker / session_summary):
- Every number comes from SQL — for each dimension we run a guarded ``GROUP BY``
  for the CURRENT window and the COMPARE window, then diff member-by-member.
- Exactly ONE small-model LLM call, and only for the one-line implication. When
  no model is handed in we return a deterministic templated implication instead.
- READ-ONLY + FAIL-CLOSED: any guard / SQL / parse error degrades to empty movers
  and a safe implication. This function NEVER raises.
- Per-user visibility holds: clients are built through
  ``DataSourceService.construct_clients`` (the same access-gated path the Explore
  engine agent uses) and every query is passed through ``apply_row_filter`` before
  execution, so batch-synced connectors (OpenProject / GLPI) only see the
  signed-in user's rows.

Public surface
--------------
    async def explain_drivers(db, organization, data_source_id, *, measure_sql,
        measure_label, dimensions, time_range, compare_range, top_k=3, llm=None,
        current_user=None) -> dict

Returns ``{lead_dimension, dimensions:[{dimension, movers:[{name, delta, dir}]}],
implication}``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Never send a runaway number of members to the diff / prompt.
_MAX_MEMBERS = 500


# ---------------------------------------------------------------------------
# SQL assembly (read-only GROUP BY per window)
# ---------------------------------------------------------------------------

def _sql_literal(value: Any) -> str:
    """Single-quote a value as a SQL string literal (basic escaping)."""
    return "'" + str(value).replace("'", "''") + "'"


def _qi(ident: str) -> str:
    """Double-quote a SQL identifier (ANSI), part-by-part for dotted names, so
    columns/tables with spaces are valid. Empty → ''."""
    ident = (ident or "").strip()
    if not ident:
        return ""
    if ident.startswith('"') and ident.endswith('"'):
        return ident
    return ".".join('"' + p.replace('"', '""') + '"' for p in ident.split(".") if p != "")


def _where_from_range(rng: Any) -> str:
    """Build a ``WHERE`` clause from a time-range spec.

    Accepts ``{"column", "start"|"from", "end"|"to"}``. When no column is given
    (or the spec is empty) returns ``""`` — the two windows then read the same
    rows and every delta is 0 (safe, no leak).
    """
    if not isinstance(rng, dict):
        return ""
    col = rng.get("column") or rng.get("date_column")
    if not col:
        return ""
    start = rng.get("start", rng.get("from"))
    end = rng.get("end", rng.get("to"))
    clauses: List[str] = []
    if start not in (None, ""):
        clauses.append(f"{_qi(col)} >= {_sql_literal(start)}")
    if end not in (None, ""):
        # half-open interval [start, end) so adjacent windows don't double-count
        clauses.append(f"{_qi(col)} < {_sql_literal(end)}")
    if not clauses:
        return ""
    return " WHERE " + " AND ".join(clauses)


def _build_group_sql(table: str, column: str, measure_sql: str, rng: Any) -> str:
    """`SELECT <dim> AS __dim, <measure> AS __val FROM <table> [WHERE ...] GROUP BY <dim>`."""
    where = _where_from_range(rng)
    qcol, qtable = _qi(column), _qi(table)
    return (
        f"SELECT {qcol} AS __dim, {measure_sql} AS __val "
        f"FROM {qtable}{where} GROUP BY {qcol}"
    )


async def _run_group_by(client: Any, sql: str) -> Dict[str, float]:
    """Run one guarded GROUP BY → ``{member_name: value}``. Fail-closed to ``{}``."""
    try:
        from app.ai.code_execution.query_guard import apply_row_filter

        guarded = apply_row_filter(client, sql)  # per-user row filter (pass-through if not guarded)
        df = await client.aexecute_query(guarded)
        if df is None or len(df) == 0:
            return {}
        out: Dict[str, float] = {}
        # Positional access — the first column is the dimension, the second the
        # measure, regardless of how the engine echoes the aliases.
        for _, r in df.head(_MAX_MEMBERS).iterrows():
            try:
                name = r.iloc[0]
                raw = r.iloc[1]
                if name is None:
                    continue
                out[str(name)] = float(raw) if raw is not None else 0.0
            except Exception:
                continue
        return out
    except Exception as exc:
        logger.warning("explain_drivers: group-by failed: %s", exc)
        return {}


def _rank_movers(current: Dict[str, float], previous: Dict[str, float], top_k: int) -> List[Dict[str, Any]]:
    """Member-by-member delta = current - previous, ranked by |delta| desc."""
    movers: List[Dict[str, Any]] = []
    for name in set(current) | set(previous):
        delta = current.get(name, 0.0) - previous.get(name, 0.0)
        if delta == 0:
            continue
        movers.append({
            "name": name,
            "delta": round(delta, 6),
            "dir": "up" if delta > 0 else "down",
        })
    movers.sort(key=lambda m: abs(m["delta"]), reverse=True)
    return movers[: max(1, int(top_k or 3))]


# ---------------------------------------------------------------------------
# One-line business implication (ONE cheap LLM call, fail-soft)
# ---------------------------------------------------------------------------

def _templated_implication(measure_label: str, lead_dim: Optional[str], movers: List[Dict[str, Any]]) -> str:
    """Deterministic fallback used when no LLM is available (or the call fails)."""
    if not movers:
        return f"No material driver of the change in {measure_label} was found across the dimensions checked."
    top = movers[0]
    where = f" in {lead_dim}" if lead_dim else ""
    others = len([m for m in movers if m["dir"] == top["dir"]]) - 1
    concentrated = "concentrated in a single member" if others <= 0 else f"led by '{top['name']}' with {others} more moving the same way"
    return (
        f"The change in {measure_label} is largely driven{where} by '{top['name']}' "
        f"({top['dir']}); the movement is {concentrated}, which looks more like a "
        f"specific shift than broad-based variance."
    )


def _build_implication_prompt(measure_label: str, lead_dim: Optional[str], movers: List[Dict[str, Any]]) -> str:
    lines = [f"- {m['name']}: {m['dir']} by {m['delta']}" for m in movers[:6]]
    return (
        "You are a data analyst. A measure changed between two periods. Below are the "
        "top movers (by absolute contribution to the change) for the dimension that "
        "concentrated the most movement.\n\n"
        f"Measure: {measure_label}\n"
        f"Lead dimension: {lead_dim or 'n/a'}\n"
        "Top movers (member: direction by delta):\n"
        + "\n".join(lines)
        + "\n\nWrite ONE concise sentence (max 30 words) stating the likely business "
        "implication of this pattern (e.g. whether it looks like a campaign / "
        "line-item ramp, a one-off, or normal variance). Return ONLY the sentence, "
        "no preamble, no markdown."
    )


async def _llm_implication(llm: Any, measure_label: str, lead_dim: Optional[str], movers: List[Dict[str, Any]]) -> str:
    """ONE small-model inference for the implication line. Fail-soft to template."""
    if llm is None or not movers:
        return _templated_implication(measure_label, lead_dim, movers)
    try:
        prompt = _build_implication_prompt(measure_label, lead_dim, movers)

        def _infer() -> str:
            from app.ai.llm.llm import LLM
            from app.dependencies import async_session_maker

            return LLM(llm, usage_session_maker=async_session_maker).inference(
                prompt, usage_scope="explain_drivers"
            )

        raw = await asyncio.to_thread(_infer)
        text = (raw or "").strip().strip('"').strip()
        # Keep it to a single line; drop any accidental preamble/markdown.
        text = text.replace("\n", " ").strip()
        if not text:
            return _templated_implication(measure_label, lead_dim, movers)
        return text
    except Exception:
        logger.warning("explain_drivers: implication LLM call failed", exc_info=True)
        return _templated_implication(measure_label, lead_dim, movers)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def explain_drivers(
    db,
    organization,
    data_source_id: str,
    *,
    measure_sql: str,
    measure_label: str,
    dimensions: List[Dict[str, str]],
    time_range: Any,
    compare_range: Any,
    top_k: int = 3,
    llm: Any = None,
    current_user: Any = None,
) -> Dict[str, Any]:
    """Decompose a measure's change by dimension into ranked movers + implication.

    NEVER raises — every failure path returns a safe payload with empty movers.
    """
    safe: Dict[str, Any] = {"lead_dimension": None, "dimensions": [], "implication": ""}
    measure_label = measure_label or "the measure"

    if not measure_sql or not isinstance(dimensions, list) or not dimensions:
        safe["implication"] = _templated_implication(measure_label, None, [])
        return safe

    try:
        from sqlalchemy import select
        from app.models.data_source import DataSource
        from app.services.data_source_service import DataSourceService

        res = await db.execute(
            select(DataSource).where(
                DataSource.id == str(data_source_id),
                DataSource.organization_id == str(organization.id),
            )
        )
        data_source = res.scalar_one_or_none()
        if data_source is None:
            safe["implication"] = _templated_implication(measure_label, None, [])
            return safe

        # Access-gated, row-filter-stamped clients (per-user visibility holds).
        clients = await DataSourceService().construct_clients(db, data_source, current_user)
        if not clients:
            safe["implication"] = _templated_implication(measure_label, None, [])
            return safe
        # Single-source Explore surface: use the first constructed client.
        client = next(iter(clients.values()))
    except Exception as exc:
        logger.warning("explain_drivers: client construction failed: %s", exc)
        safe["implication"] = _templated_implication(measure_label, None, [])
        return safe

    dim_results: List[Dict[str, Any]] = []
    best_dim: Optional[str] = None
    best_abs = -1.0

    for dim in dimensions:
        try:
            table = (dim or {}).get("table")
            column = (dim or {}).get("column")
            if not table or not column:
                continue
            label = str(column)

            cur_sql = _build_group_sql(str(table), str(column), measure_sql, time_range)
            prev_sql = _build_group_sql(str(table), str(column), measure_sql, compare_range)

            current = await _run_group_by(client, cur_sql)
            previous = await _run_group_by(client, prev_sql)

            movers = _rank_movers(current, previous, top_k)
            dim_results.append({"dimension": label, "movers": movers})

            # Lead = dimension whose single largest mover has the biggest |delta|
            # (the most concentrated movement).
            if movers:
                lead_abs = abs(movers[0]["delta"])
                if lead_abs > best_abs:
                    best_abs = lead_abs
                    best_dim = label
        except Exception as exc:
            logger.warning("explain_drivers: dimension '%s' failed: %s", dim, exc)
            dim_results.append({"dimension": str((dim or {}).get("column") or "?"), "movers": []})

    lead_movers: List[Dict[str, Any]] = []
    for d in dim_results:
        if d["dimension"] == best_dim:
            lead_movers = d["movers"]
            break

    implication = await _llm_implication(llm, measure_label, best_dim, lead_movers)

    return {
        "lead_dimension": best_dim,
        "dimensions": dim_results,
        "implication": implication,
    }
