"""Doc-drop endpoint (HYBRID_DOC_DROP, P3).

One route: analyze an already-uploaded document → a structured brief (what it is,
key insights, suggested actions/questions), optionally posted into a report so it
renders in the conversation. Flag-gated, org-scoped, fail-soft.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.user import User
from app.models.organization import Organization
from app.models.file import File

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/analyze", response_model=dict)
async def analyze(
    body: dict = Body(...),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Analyze one uploaded document → {ok, brief, markdown, ...}.

    Body: {file_id, report_id?}. The file is loaded ORG-SCOPED. When report_id is
    given the brief is also written into that report as a chat turn. 404 when the
    flag is off (feature simply absent)."""
    try:
        from app.settings.hybrid_flags import flags
        if not flags.DOC_DROP:
            raise HTTPException(status_code=404, detail="not found")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=404, detail="not found")

    file_id = (body.get("file_id") or "").strip()
    if not file_id:
        raise HTTPException(status_code=400, detail="file_id is required")
    report_id = (body.get("report_id") or None)

    file = (await db.execute(
        select(File).where(File.id == file_id,
                           File.organization_id == str(organization.id))
    )).scalar_one_or_none()
    if file is None:
        raise HTTPException(status_code=404, detail="file not found")

    from app.services.doc_drop import analyze_document
    result = await analyze_document(
        db, organization=organization, user=current_user, file=file,
        report_id=report_id,
    )
    return result
