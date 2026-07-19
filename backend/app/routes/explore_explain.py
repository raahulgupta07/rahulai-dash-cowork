"""Explore → Explain (E) driver-attribution route.

Backs the dashboard's "Explain" button. Given a measure + two time windows,
returns the ranked movers per dimension plus a one-line business implication
(numbers from SQL, only the implication is LLM).

Gated on ``flags.EXPLAIN_DRIVERS`` (404 when off), org-scoped, fail-soft. Reuses
the SAME service function the agent tool calls (``services/explore/explain``) so
there is exactly one decomposition implementation.

Prefix convention: matches sibling ``intelligence.py`` — the ``/api`` prefix is
declared IN-FILE (``APIRouter(prefix="/api/explore")``), and ``main.py`` includes
this router with NO extra prefix.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import current_user
from app.dependencies import get_async_db, get_current_organization
from app.models.organization import Organization
from app.models.user import User
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/explore", tags=["explore"])


class ExplainDimension(BaseModel):
    table: str
    column: str


class ExplainRequest(BaseModel):
    data_source_id: str
    measure: Optional[str] = None  # human label / measure id (echo-only)
    measure_sql: str = Field(..., description="Aggregate SQL expression, e.g. SUM(amount).")
    measure_label: Optional[str] = None
    dimensions: List[ExplainDimension] = Field(default_factory=list)
    time_range: Any = None
    compare_range: Any = None
    top_k: int = 3


@router.post("/explain")
async def explain(
    body: ExplainRequest,
    current_user: User = Depends(current_user),
    organization: Organization = Depends(get_current_organization),
    db: AsyncSession = Depends(get_async_db),
):
    """Decompose a measure's change by dimension into ranked movers + implication."""
    if not flags.EXPLAIN_DRIVERS:
        raise HTTPException(status_code=404, detail="Explain drivers is not enabled.")

    try:
        from app.services.explore.explain import explain_drivers
        from app.services.llm_service import LLMService

        # Cheap/small org default model — same tier as sense_maker / followups.
        try:
            model = await LLMService().get_default_model(
                db, organization, current_user, is_small=True
            )
        except Exception:
            model = None

        payload = await explain_drivers(
            db,
            organization,
            body.data_source_id,
            measure_sql=body.measure_sql,
            measure_label=body.measure_label or body.measure or "the measure",
            dimensions=[d.model_dump() for d in body.dimensions],
            time_range=body.time_range,
            compare_range=body.compare_range,
            top_k=body.top_k,
            llm=model,
            current_user=current_user,
        )
        return payload
    except Exception:
        logger.warning("explore/explain failed", exc_info=True)
        # Fail-soft: never 500 the Explain button.
        return {"lead_dimension": None, "dimensions": [], "implication": ""}
