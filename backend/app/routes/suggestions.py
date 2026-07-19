"""Selection-driven suggested questions (HYBRID_SUGGESTED_QUESTIONS).

POST /api/suggestions/questions {data_source_ids:[...]} -> {build,analyze,brief,automate}.
Flag-gated: OFF -> empty buckets (route mounted always, feature invisible until on).
Fail-soft everywhere; never raises to the caller.
"""
from fastapi import APIRouter, Depends, Body
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.user import User
from app.models.organization import Organization
from app.services.suggested_questions import generate_suggested_questions, _empty

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.SUGGESTED_QUESTIONS)
    except Exception:
        return False


@router.post("/questions", response_model=dict)
async def suggest_questions(
    data_source_ids: Optional[List[str]] = Body(default=None, embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    if not _flag_on():
        return _empty()
    try:
        return await generate_suggested_questions(
            db, organization, current_user, data_source_ids=data_source_ids
        )
    except Exception:
        return _empty()
