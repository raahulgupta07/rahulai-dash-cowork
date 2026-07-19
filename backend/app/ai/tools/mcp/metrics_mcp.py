"""MCP Tools: governed metrics catalog over MCP (Rill P6, Piece A).

Exposes the org's *approved* Metrics Catalog (`app.models.metric_definition.MetricDefinition`)
to external MCP clients (Claude Desktop, Cursor, ...) as three READ-ONLY tools:

- ``list_metrics``     — approved metrics for an org/data source (name + description)
- ``get_metric_spec``  — one metric's definition/expression/table_ref
- ``query_metric``     — runs the metric's ``sql_calc`` read-only and returns a capped result

Governance: only ``status == 'approved'`` metrics are ever visible (draft/pending/rejected
metrics never reach an external client). Execution reuses the EXACT same read-only guard +
query path as the internal ``POST /metrics/{id}/test`` endpoint (`app.routes.knowledge`):
``_is_read_only_sql`` (single SELECT/WITH statement, no DDL/DML) +
``DataSource.get_client().aexecute_query()``. Every metric access is also gated by the
caller's actual data-source access (`user_can_access_data_source`) — a user who can't see a
data source can't list/read/query its metrics over MCP either.

Additive, new file. Registration: see ``app/ai/tools/mcp/__init__.py`` — gate on
``flags.MCP_METRICS`` (flag + property already exist in hybrid_flags.py, added for Rill P6;
this file does not touch hybrid_flags.py). Tools are only appended to ``MCP_TOOLS`` when the
flag is on for the *current* org context is not knowable at import time (MCP_TOOLS is a
module-level dict, org-agnostic) — so each tool's own ``is_available``/``execute`` re-checks
``flags.MCP_METRICS`` and fails closed (empty list / not-found) when OFF, mirroring how other
gated MCP tools in this codebase behave. See the registration note in ``__init__.py`` for the
one line that must be added there (NOT in main.py).
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.mcp.base import MCPTool
from app.models.user import User
from app.models.organization import Organization
from app.models.data_source import DataSource
from app.models.metric_definition import MetricDefinition
from app.settings.hybrid_flags import flags

# Reuse the EXACT read-only guard used by the internal metrics test endpoint so MCP callers
# get the identical safety net (single SELECT/WITH, no DDL/DML, no multi-statement).
from app.routes.knowledge import _is_read_only_sql

_ROW_CAP = 100


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------

class ListMetricsInput(BaseModel):
    data_source_id: Optional[str] = None


class GetMetricSpecInput(BaseModel):
    metric_id: str


class QueryMetricInput(BaseModel):
    metric_id: str
    limit: Optional[int] = None


async def _user_may_access_ds(db: AsyncSession, user: User, organization: Organization, data_source_id: str) -> bool:
    try:
        from app.core.permission_resolver import user_can_access_data_source
        ds_res = await db.execute(
            select(DataSource).where(
                DataSource.id == data_source_id,
                DataSource.organization_id == str(organization.id),
            )
        )
        ds = ds_res.scalar_one_or_none()
        if ds is None:
            return False
        return await user_can_access_data_source(db, str(user.id), str(organization.id), ds)
    except Exception:
        # Fail closed: any error resolving access = no access.
        return False


class ListMetricsMCPTool(MCPTool):
    """List the org's *approved* metrics (governed catalog), optionally scoped to one agent."""

    name = "list_metrics"
    description = (
        "List approved business metrics from the governed Metrics Catalog. "
        "Returns each metric's name and description only (no SQL, no data). "
        "Pass data_source_id to scope to one data agent; omit to list across all "
        "data sources you can access. Use get_metric_spec for the full definition "
        "and query_metric to run one read-only."
    )

    @property
    def is_available(self) -> bool:
        return bool(flags.MCP_METRICS)

    @property
    def input_schema(self) -> Dict[str, Any]:
        return ListMetricsInput.model_json_schema()

    async def execute(
        self,
        args: Dict[str, Any],
        db: AsyncSession,
        user: User,
        organization: Organization,
    ) -> Dict[str, Any]:
        if not flags.MCP_METRICS:
            return {"metrics": [], "error": "MCP metrics catalog is not enabled for this organization."}

        input_data = ListMetricsInput(**args)

        query = select(MetricDefinition).where(
            MetricDefinition.organization_id == str(organization.id),
            MetricDefinition.status == "approved",
        )
        if input_data.data_source_id:
            if not await _user_may_access_ds(db, user, organization, input_data.data_source_id):
                return {"metrics": [], "error": "Data source not found or not accessible."}
            query = query.where(MetricDefinition.data_source_id == input_data.data_source_id)

        query = query.order_by(MetricDefinition.name.asc())
        rows = (await db.execute(query)).scalars().all()

        metrics: List[Dict[str, Any]] = []
        for m in rows:
            # Re-check per-row access when no data_source_id filter was given (cross-DS list).
            if not input_data.data_source_id:
                if not await _user_may_access_ds(db, user, organization, str(m.data_source_id)):
                    continue
            metrics.append({
                "id": str(m.id),
                "name": m.name,
                "description": m.definition or "",
                "data_source_id": str(m.data_source_id),
            })

        return {"metrics": metrics}


class GetMetricSpecMCPTool(MCPTool):
    """Return one approved metric's full definition/expression/table_ref."""

    name = "get_metric_spec"
    description = (
        "Get the full specification of one approved metric from the governed Metrics "
        "Catalog: its business definition, the table it's calculated from, and its SQL "
        "expression. Read-only, does not execute the SQL — use query_metric for that."
    )

    @property
    def is_available(self) -> bool:
        return bool(flags.MCP_METRICS)

    @property
    def input_schema(self) -> Dict[str, Any]:
        return GetMetricSpecInput.model_json_schema()

    async def execute(
        self,
        args: Dict[str, Any],
        db: AsyncSession,
        user: User,
        organization: Organization,
    ) -> Dict[str, Any]:
        if not flags.MCP_METRICS:
            return {"success": False, "error": "MCP metrics catalog is not enabled for this organization."}

        input_data = GetMetricSpecInput(**args)

        res = await db.execute(
            select(MetricDefinition).where(
                MetricDefinition.id == input_data.metric_id,
                MetricDefinition.organization_id == str(organization.id),
                MetricDefinition.status == "approved",
            )
        )
        metric = res.scalar_one_or_none()
        if metric is None:
            return {"success": False, "error": "Metric not found or not approved."}

        if not await _user_may_access_ds(db, user, organization, str(metric.data_source_id)):
            return {"success": False, "error": "Metric not found or not approved."}

        return {
            "success": True,
            "id": str(metric.id),
            "name": metric.name,
            "description": metric.definition or "",
            "table_ref": metric.table_ref or "",
            "expression": metric.sql_calc or "",
            "data_source_id": str(metric.data_source_id),
        }


class QueryMetricMCPTool(MCPTool):
    """Run one approved metric's sql_calc read-only and return a capped tabular result."""

    name = "query_metric"
    description = (
        "Run an approved metric's SQL calculation READ-ONLY against its data source and "
        "return the result (capped rows). Reuses the same read-only guard and query path as "
        "the internal metrics catalog (single SELECT/WITH statement only, no writes)."
    )

    @property
    def is_available(self) -> bool:
        return bool(flags.MCP_METRICS)

    @property
    def input_schema(self) -> Dict[str, Any]:
        return QueryMetricInput.model_json_schema()

    async def execute(
        self,
        args: Dict[str, Any],
        db: AsyncSession,
        user: User,
        organization: Organization,
    ) -> Dict[str, Any]:
        if not flags.MCP_METRICS:
            return {"ok": False, "error": "MCP metrics catalog is not enabled for this organization."}

        input_data = QueryMetricInput(**args)

        res = await db.execute(
            select(MetricDefinition).where(
                MetricDefinition.id == input_data.metric_id,
                MetricDefinition.organization_id == str(organization.id),
                MetricDefinition.status == "approved",
            )
        )
        metric = res.scalar_one_or_none()
        if metric is None:
            return {"ok": False, "error": "Metric not found or not approved."}

        if not await _user_may_access_ds(db, user, organization, str(metric.data_source_id)):
            return {"ok": False, "error": "Metric not found or not approved."}

        sql = (metric.sql_calc or "").strip()
        if not sql:
            return {"ok": False, "error": "no SQL"}
        if not _is_read_only_sql(sql):
            return {"ok": False, "error": "only a single read-only SELECT/WITH statement is allowed"}

        ds_res = await db.execute(
            select(DataSource).where(
                DataSource.id == metric.data_source_id,
                DataSource.organization_id == str(organization.id),
            )
        )
        data_source = ds_res.scalar_one_or_none()
        if data_source is None:
            return {"ok": False, "error": "data source not found"}

        try:
            client = data_source.get_client()
            df = await client.aexecute_query(sql)
        except Exception as e:  # noqa: BLE001 — surface as a tool result, not a 500
            return {"ok": False, "error": str(e)[:500]}

        cap = min(input_data.limit, _ROW_CAP) if input_data.limit else _ROW_CAP
        capped = df.head(cap)
        return {
            "ok": True,
            "columns": [str(c) for c in capped.columns.tolist()],
            "rows": capped.astype(object).where(capped.notnull(), None).values.tolist(),
            "row_count": int(len(df)),
            "truncated": bool(len(df) > cap),
        }


METRICS_MCP_TOOLS = {
    "list_metrics": ListMetricsMCPTool,
    "get_metric_spec": GetMetricSpecMCPTool,
    "query_metric": QueryMetricMCPTool,
}
