"""build_metrics_view Tool — AUTHOR a declarative metrics-view spec (Rill-style).

The agent does NOT write dashboard code. It picks measures + dimensions + a time
dimension from the org's APPROVED semantic layer; this tool validates every pick
against the real approved sets (closed enums — unknown measures/dimensions are
dropped, never invented), builds a governed JSON spec, and persists it as a
``MetricsView`` row. A native renderer draws the KPI rail + dimension
leaderboards from the spec.

Self-gates on ``flags.METRICS_VIEW``: when the flag is OFF the tool is a no-op
(yields a ToolError/skip), so a fresh deploy behaves like upstream. Native
ToolRegistry pattern (auto-registered via implementations/). Fail-soft — never
raises out of run_stream.
"""
from typing import AsyncIterator, Dict, Any, List, Optional, Tuple, Type
import logging

from pydantic import BaseModel
from sqlalchemy import select, func

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolEndEvent,
    ToolErrorEvent,
)
from app.ai.tools.schemas.build_metrics_view import (
    BuildMetricsViewInput,
    BuildMetricsViewOutput,
)
from app.settings.hybrid_flags import flags
from app.models.metric_definition import MetricDefinition
from app.models.semantic_table import SemanticTable, SemanticColumn

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pure spec builder / validator (own copy — mirrors dashboard_spec.py style,
# closed enums enforced from the resolved sets). Never raise.
# ---------------------------------------------------------------------------

def _normalize(s: Any) -> str:
    """Lowercase + strip non-alphanumerics for tolerant matching."""
    try:
        return "".join(ch for ch in str(s or "").lower() if ch.isalnum())
    except Exception:
        return ""


def _split_ref(ref: str) -> Tuple[Optional[str], str]:
    """Split a "table.column" ref into (table, column). Bare column → (None, column)."""
    raw = str(ref or "").strip()
    if "." in raw:
        table, _, column = raw.rpartition(".")
        return table.strip() or None, column.strip()
    return None, raw


def _is_time_type(type_str: str) -> bool:
    """True when a semantic column type looks like a date/datetime/timestamp."""
    t = str(type_str or "").lower()
    return any(tok in t for tok in ("date", "time", "timestamp", "datetime"))


def build_metrics_view_spec(
    *,
    title: str,
    data_source_id: str,
    measures: List[Dict[str, str]],
    dimensions: List[Dict[str, str]],
    time_dim: Optional[Dict[str, str]],
    default_compare: str,
) -> Dict[str, Any]:
    """Build the declarative metrics-view spec. Never raises."""
    try:
        return {
            "version": 1,
            "kind": "metrics_view",
            "title": title or "Untitled Metrics View",
            "data_source_id": str(data_source_id or ""),
            "measures": [
                {
                    "key": m.get("name", ""),
                    "name": m.get("name", ""),
                    "label": m.get("name", ""),
                    "table_ref": m.get("table_ref", ""),
                    "sql_calc": m.get("sql_calc", ""),
                    # measure_sql = the aggregate expression the Explore engine
                    # runs (SELECT dim, <measure_sql> ... GROUP BY dim). Prefer the
                    # governed metric's sql_calc; fall back to a row count so a
                    # leaderboard never renders blank.
                    "measure_sql": (m.get("sql_calc") or "").strip() or "COUNT(*)",
                }
                for m in (measures or [])
            ],
            "dimensions": [
                {"table": d.get("table", ""), "column": d.get("column", "")}
                for d in (dimensions or [])
            ],
            "time_dim": (
                {"table": time_dim.get("table", ""), "column": time_dim.get("column", "")}
                if time_dim
                else None
            ),
            "default_compare": default_compare or "previous_period",
            "governed": True,
        }
    except Exception:
        return {
            "version": 1,
            "kind": "metrics_view",
            "title": title or "",
            "data_source_id": str(data_source_id or ""),
            "measures": [],
            "dimensions": [],
            "time_dim": None,
            "default_compare": "previous_period",
            "governed": True,
        }


def validate_metrics_view_spec(
    spec: Dict[str, Any],
    allowed_measures: set,
    allowed_dimensions: set,
) -> bool:
    """Closed-enum validation — measures/dims must be from the resolved sets.

    This is the whole point: the agent can only pick real, approved entities.
    Never raises.
    """
    try:
        if not isinstance(spec, dict):
            return False
        if spec.get("kind") != "metrics_view":
            return False
        measures = spec.get("measures")
        dimensions = spec.get("dimensions")
        if not isinstance(measures, list) or not isinstance(dimensions, list):
            return False
        if not measures:
            return False  # at least one valid measure required
        for m in measures:
            if not isinstance(m, dict) or _normalize(m.get("name")) not in allowed_measures:
                return False
        for d in dimensions:
            if not isinstance(d, dict) or _normalize(d.get("column")) not in allowed_dimensions:
                return False
        td = spec.get("time_dim")
        if td is not None:
            if not isinstance(td, dict) or _normalize(td.get("column")) not in allowed_dimensions:
                return False
        return True
    except Exception:
        return False


class BuildMetricsViewTool(Tool):
    """Author a governed, declarative metrics-view spec from the approved layer."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="build_metrics_view",
            description=(
                "Author a declarative metrics-view (Rill-style KPI workbench) for a "
                "data source. You do NOT write dashboard code — you pick measures and "
                "dimensions from the approved semantic layer; a native renderer draws "
                "the KPI rail + dimension leaderboards. List ONLY real measures "
                "(approved metric names from the org's Metrics Catalog) and real "
                "dimensions (approved columns, \"table.column\" ok); unknown ones are "
                "dropped, never invented. The org's approved measures/dimensions are "
                "available in your grounded context — reference those exact names."
            ),
            category="action",
            version="1.0.0",
            input_schema=BuildMetricsViewInput.model_json_schema(),
            output_schema=BuildMetricsViewOutput.model_json_schema(),
            max_retries=1,
            timeout_seconds=20,
            idempotent=False,
            tags=["metrics", "knowledge", "dashboard", "semantic"],
            examples=[
                {
                    "input": {
                        "data_source_id": "<ds-uuid>",
                        "title": "Revenue Overview",
                        "measures": ["Total Revenue", "Active Customers"],
                        "dimensions": ["orders.region", "orders.channel"],
                        "time_dim": "orders.order_date",
                    },
                    "description": "Author a metrics-view from approved measures + dimensions",
                },
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return BuildMetricsViewInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return BuildMetricsViewOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        # Gate the WHOLE tool on the flag — no-op when off.
        if not flags.METRICS_VIEW:
            yield ToolErrorEvent(
                type="tool.error",
                payload={
                    "error": "Metrics-view is not enabled.",
                    "code": "FEATURE_DISABLED",
                },
            )
            return

        try:
            data = BuildMetricsViewInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        yield ToolStartEvent(
            type="tool.start",
            payload={
                "data_source_id": data.data_source_id,
                "title": data.title,
                "measures": data.measures,
                "dimensions": data.dimensions,
            },
        )

        db = runtime_ctx.get("db")
        organization = runtime_ctx.get("organization")
        if not db or not organization:
            yield ToolErrorEvent(
                type="tool.error",
                payload={
                    "error": "Missing required runtime context (db, organization)",
                    "code": "MISSING_CONTEXT",
                },
            )
            return

        try:
            org_id = str(organization.id)
            ds_id = str(data.data_source_id)
            notes: List[str] = []

            # -------------------------------------------------------------
            # 1. Resolve approved measures from the Metrics Catalog.
            # -------------------------------------------------------------
            metric_rows = (
                await db.execute(
                    select(MetricDefinition)
                    .where(MetricDefinition.organization_id == org_id)
                    .where(MetricDefinition.data_source_id == ds_id)
                    .where(MetricDefinition.status == "approved")
                )
            ).scalars().all()
            # normalized name -> row
            metric_by_norm = {_normalize(r.name): r for r in metric_rows if r.name}

            resolved_measures: List[Dict[str, str]] = []
            allowed_measure_norms: set = set()
            dropped_measures: List[str] = []
            seen_m: set = set()
            for req in (data.measures or []):
                norm = _normalize(req)
                row = metric_by_norm.get(norm)
                if row is None:
                    dropped_measures.append(req)
                    continue
                if norm in seen_m:
                    continue
                seen_m.add(norm)
                allowed_measure_norms.add(norm)
                resolved_measures.append(
                    {
                        "name": row.name,
                        "table_ref": row.table_ref or "",
                        "sql_calc": row.sql_calc or "",
                    }
                )
            if dropped_measures:
                notes.append(
                    f"Dropped {len(dropped_measures)} unknown measure(s): "
                    + ", ".join(dropped_measures)
                )

            # -------------------------------------------------------------
            # 2. Resolve approved dimensions from the Semantic layer.
            # -------------------------------------------------------------
            col_rows = (
                await db.execute(
                    select(SemanticColumn, SemanticTable.table_name)
                    .join(SemanticTable, SemanticColumn.semantic_table_id == SemanticTable.id)
                    .where(SemanticTable.organization_id == org_id)
                    .where(SemanticTable.data_source_id == ds_id)
                    .where(SemanticColumn.status == "approved")
                )
            ).all()
            # normalized column name -> (table_name, column_name, type)
            col_by_norm: Dict[str, Tuple[str, str, str]] = {}
            time_candidates: List[Tuple[str, str]] = []  # (table, column)
            for sc, table_name in col_rows:
                norm = _normalize(sc.name)
                if not norm:
                    continue
                col_by_norm.setdefault(norm, (table_name or "", sc.name, sc.type or ""))
                if _is_time_type(sc.type):
                    time_candidates.append((table_name or "", sc.name))

            allowed_dimension_norms: set = set(col_by_norm.keys())
            resolved_dimensions: List[Dict[str, str]] = []
            dropped_dimensions: List[str] = []
            seen_d: set = set()
            for req in (data.dimensions or []):
                _tbl, col = _split_ref(req)
                norm = _normalize(col)
                hit = col_by_norm.get(norm)
                if hit is None:
                    dropped_dimensions.append(req)
                    continue
                if norm in seen_d:
                    continue
                seen_d.add(norm)
                resolved_dimensions.append({"table": hit[0], "column": hit[1]})
            if dropped_dimensions:
                notes.append(
                    f"Dropped {len(dropped_dimensions)} unknown dimension(s): "
                    + ", ".join(dropped_dimensions)
                )

            # -------------------------------------------------------------
            # 3. Pick/validate the time dimension.
            # -------------------------------------------------------------
            resolved_time_dim: Optional[Dict[str, str]] = None
            if data.time_dim:
                _tbl, col = _split_ref(data.time_dim)
                norm = _normalize(col)
                hit = col_by_norm.get(norm)
                if hit is not None:
                    resolved_time_dim = {"table": hit[0], "column": hit[1]}
                    # Ensure the time_dim column is a validatable dimension.
                    allowed_dimension_norms.add(norm)
                else:
                    notes.append(f"Requested time_dim '{data.time_dim}' not found; auto-picking.")
            if resolved_time_dim is None and time_candidates:
                tbl, col = time_candidates[0]
                resolved_time_dim = {"table": tbl, "column": col}
                allowed_dimension_norms.add(_normalize(col))
                notes.append(f"Auto-picked time dimension '{col}'.")

            # -------------------------------------------------------------
            # 4. Hard-fail only when ZERO valid measures survive.
            # -------------------------------------------------------------
            if not resolved_measures:
                output = BuildMetricsViewOutput(
                    success=False,
                    dropped_measures=dropped_measures,
                    dropped_dimensions=dropped_dimensions,
                    notes=notes,
                    message=(
                        "No approved measures matched — a metrics-view needs at least "
                        "one real measure from the org's Metrics Catalog."
                    ),
                )
                yield ToolEndEvent(
                    type="tool.end",
                    payload={
                        "output": output.model_dump(),
                        "observation": {"summary": "build_metrics_view: 0 valid measures — nothing built."},
                    },
                )
                return

            # -------------------------------------------------------------
            # 5. Build + validate the spec (closed enums).
            # -------------------------------------------------------------
            spec = build_metrics_view_spec(
                title=data.title,
                data_source_id=ds_id,
                measures=resolved_measures,
                dimensions=resolved_dimensions,
                time_dim=resolved_time_dim,
                default_compare=data.default_compare,
            )
            if not validate_metrics_view_spec(spec, allowed_measure_norms, allowed_dimension_norms):
                output = BuildMetricsViewOutput(
                    success=False,
                    spec=spec,
                    dropped_measures=dropped_measures,
                    dropped_dimensions=dropped_dimensions,
                    notes=notes + ["Spec failed closed-enum validation."],
                    message="Built spec did not pass validation.",
                )
                yield ToolEndEvent(
                    type="tool.end",
                    payload={
                        "output": output.model_dump(),
                        "observation": {"summary": "build_metrics_view: spec failed validation."},
                    },
                )
                return

            # -------------------------------------------------------------
            # 6. Persist a MetricsView row (fail-soft if not migrated yet).
            # -------------------------------------------------------------
            metrics_view_id: Optional[str] = None
            try:
                from app.models.metrics_view import MetricsView  # created in parallel

                mv = MetricsView(
                    name=data.title,
                    organization_id=org_id,
                    data_source_id=ds_id,
                    config=spec,
                    status="active",
                )
                db.add(mv)
                await db.commit()
                await db.refresh(mv)
                metrics_view_id = str(mv.id)
            except Exception as exc:
                logger.warning("build_metrics_view: MetricsView persist skipped: %s", exc)
                try:
                    await db.rollback()
                except Exception:
                    pass
                notes.append("MetricsView row not persisted (table not available yet).")

            # -------------------------------------------------------------
            # 6b. Mirror the spec onto the artifact (like create_artifact).
            # -------------------------------------------------------------
            artifact = runtime_ctx.get("artifact")
            if artifact is not None:
                try:
                    from sqlalchemy.orm.attributes import flag_modified

                    content = dict(getattr(artifact, "content", None) or {})
                    content["metrics_view"] = spec
                    artifact.content = content
                    flag_modified(artifact, "content")
                    await db.commit()
                except Exception as exc:
                    logger.warning("build_metrics_view: artifact.content update skipped: %s", exc)
                    try:
                        await db.rollback()
                    except Exception:
                        pass

            # -------------------------------------------------------------
            # 7. Done.
            # -------------------------------------------------------------
            output = BuildMetricsViewOutput(
                success=True,
                spec=spec,
                metrics_view_id=metrics_view_id,
                dropped_measures=dropped_measures,
                dropped_dimensions=dropped_dimensions,
                notes=notes,
                message=(
                    f"Built metrics-view '{data.title}' with {len(resolved_measures)} "
                    f"measure(s) and {len(resolved_dimensions)} dimension(s)."
                ),
            )
            summary = (
                f"Built metrics-view '{data.title}' "
                f"({len(resolved_measures)} measures, {len(resolved_dimensions)} dims"
                + (", time_dim set" if resolved_time_dim else ", no time_dim")
                + ")"
            )
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output.model_dump(),
                    "observation": {
                        "summary": summary,
                        "artifacts": [
                            {
                                "type": "metrics_view",
                                "title": data.title,
                                "metrics_view_id": metrics_view_id,
                                "spec": spec,
                            }
                        ],
                    },
                },
            )
        except Exception as e:
            logger.exception(f"build_metrics_view failed: {e}")
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"build_metrics_view failed: {e}", "code": "BUILD_FAILED"},
            )
