"""Passive Training Review Inbox route.

ONE org-scoped, read-only endpoint that aggregates — from NORMAL usage, not a
separate training screen — the four things the old training-session buttons
showed: negative feedback, low-confidence answers, pending proposed knowledge,
and possible instruction conflicts. Flag-gated by ``flags.CONTINUOUS_TRAINING``
(OFF -> ``{"enabled": false, "sections": []}``). Fail-soft per section.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.auth import current_user
from app.core.permissions_decorator import requires_permission
from app.dependencies import get_async_db, get_current_organization
from app.models.organization import Organization
from app.models.report import Report
from app.models.user import User
from app.services.training_inbox import build_training_inbox, apply_inbox_action
from app.settings.hybrid_flags import flags

router = APIRouter(tags=["training-inbox"])


@router.get("/reports/{report_id}/training-inbox")
@requires_permission('view_reports', model=Report, owner_only=True, allow_public=True)
async def get_training_inbox(
    report_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    if not flags.CONTINUOUS_TRAINING:
        return {"enabled": False, "sections": []}
    return await build_training_inbox(db, report_id=report_id, organization=organization)


class InboxAction(BaseModel):
    section: str
    id: str
    action: str          # "approve" | "dismiss"
    kind: Optional[str] = None   # pending_knowledge only: semantic|metric|query


@router.post("/reports/{report_id}/training-inbox/action")
@requires_permission('view_reports', model=Report, owner_only=True, allow_public=True)
async def act_on_training_inbox(
    report_id: str,
    body: InboxAction,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    if not flags.CONTINUOUS_TRAINING:
        return {"ok": False, "enabled": False}
    return await apply_inbox_action(
        db,
        organization=organization,
        section=body.section,
        item_id=body.id,
        action=body.action,
        kind=body.kind,
    )
