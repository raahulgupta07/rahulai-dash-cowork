"""Schemas for the ``explain_drivers`` tool (Explore → Explain / driver attribution)."""
from typing import Any, List, Optional
from pydantic import BaseModel, Field


class ExplainDriversDimension(BaseModel):
    table: str = Field(..., description="Table the dimension column lives in.")
    column: str = Field(..., description="Dimension column to group by (a mover breakdown).")


class ExplainDriversInput(BaseModel):
    """Input for ``explain_drivers``.

    Decompose the CHANGE in a measure between two time windows by dimension into
    ranked movers + a one-line business implication.
    """

    data_source_id: str = Field(..., description="Data source to query (org-scoped).")
    measure_sql: str = Field(
        ..., description="Aggregate SQL expression for the measure, e.g. 'SUM(amount)'."
    )
    measure_label: str = Field(
        "the measure", description="Human-readable measure name for the implication text."
    )
    dimensions: List[ExplainDriversDimension] = Field(
        default_factory=list,
        description="Dimensions to break the change down by (each = {table, column}).",
    )
    time_range: Optional[Any] = Field(
        None,
        description=(
            "Current window spec: {column, start|from, end|to}. When no column is "
            "given no time filter is applied (both windows read the same rows)."
        ),
    )
    compare_range: Optional[Any] = Field(
        None, description="Comparison (prior) window spec, same shape as time_range."
    )
    top_k: int = Field(3, description="Number of top movers to return per dimension.")


class ExplainDriversMover(BaseModel):
    name: str
    delta: float
    dir: str  # "up" | "down"


class ExplainDriversDimensionResult(BaseModel):
    dimension: str
    movers: List[ExplainDriversMover] = Field(default_factory=list)


class ExplainDriversOutput(BaseModel):
    success: bool = True
    lead_dimension: Optional[str] = None
    dimensions: List[ExplainDriversDimensionResult] = Field(default_factory=list)
    implication: str = ""
    message: Optional[str] = None
