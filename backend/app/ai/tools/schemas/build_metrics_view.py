"""Schemas for the ``build_metrics_view`` tool.

Lets the agent AUTHOR a declarative metrics-view spec (Rill-style): it picks
measures + dimensions + a time dimension from the org's APPROVED semantic layer
and emits a validated JSON spec. The agent writes NO UI — a native renderer draws
the KPI rail + dimension leaderboards from this spec.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class BuildMetricsViewInput(BaseModel):
    """Input for ``build_metrics_view``.

    The agent may ONLY reference measures + dimensions that already exist in the
    org's approved semantic layer; unknown ones are dropped (not invented).
    """

    data_source_id: str = Field(
        ...,
        description="Data source id the metrics-view is scoped to.",
    )
    title: str = Field(
        ...,
        description="Human title for the metrics-view.",
        max_length=200,
    )
    measures: List[str] = Field(
        default_factory=list,
        description=(
            "Approved metric names (or keys) to expose as KPIs. Must exist in the "
            "org's approved Metrics Catalog for this data source."
        ),
    )
    dimensions: List[str] = Field(
        default_factory=list,
        description=(
            "Column names to slice by (\"table.column\" is accepted). Must exist "
            "in the approved Semantic layer for this data source."
        ),
    )
    time_dim: Optional[str] = Field(
        None,
        description=(
            "Optional date/datetime column to use as the time dimension "
            "(\"table.column\" ok). When omitted, the first date-typed column "
            "found in the semantic layer is auto-picked."
        ),
    )
    default_compare: str = Field(
        "previous_period",
        description="Default comparison window for the KPI rail.",
        max_length=64,
    )


class MetricsViewDimension(BaseModel):
    table: str = ""
    column: str = ""


class MetricsViewMeasure(BaseModel):
    name: str
    table_ref: str = ""
    sql_calc: str = ""


class BuildMetricsViewOutput(BaseModel):
    success: bool
    spec: Optional[Dict[str, Any]] = None
    metrics_view_id: Optional[str] = None
    dropped_measures: List[str] = Field(default_factory=list)
    dropped_dimensions: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    message: Optional[str] = None
