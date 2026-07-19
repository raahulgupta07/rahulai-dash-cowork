"""Artifact rewind / version-restore (flag HYBRID_ARTIFACT_REWIND).

In this codebase an artifact "version" = a separate ``Artifact`` row sharing the
same ``report_id`` (and ``mode``); the CURRENT/latest one is the most recent by
``created_at`` (``ArtifactService.get_latest_by_report``). Regenerating/editing a
dashboard appends a new row with ``version+1`` — so the version chain is just the
rows for that report+mode.

- GET  ``/api/reports/{report_id}/artifacts/{artifact_id}/versions`` → the chain,
        newest-first, each tagged ``is_current``.
- POST ``/api/reports/{report_id}/artifacts/{artifact_id}/restore`` {version_id}
        → copies the chosen version's content into a NEW row that becomes the
        latest/current (mirrors ``ArtifactService.duplicate``). Returns the new
        current artifact id.

Org-scoped + fail-soft. A version that does not belong to the report/artifact
chain → a clear 4xx.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.artifact import Artifact
from app.models.report import Report
from app.models.user import User
from app.models.organization import Organization
from app.services.artifact_service import ArtifactService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")
service = ArtifactService()


class RestoreBody(BaseModel):
    version_id: str


async def _require_report(db: AsyncSession, report_id: str, organization: Organization) -> Report:
    report = (
        await db.execute(
            select(Report)
            .where(Report.id == report_id)
            .where(Report.organization_id == organization.id)
            .where(Report.deleted_at == None)  # noqa: E711
        )
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


async def _version_chain(db: AsyncSession, report_id: str, mode: str):
    """All artifact rows for this report + mode, newest-first."""
    rows = list(
        (
            await db.execute(
                select(Artifact)
                .where(Artifact.report_id == report_id)
                .where(Artifact.mode == mode)
                .where(Artifact.deleted_at == None)  # noqa: E711
                .order_by(Artifact.created_at.desc())
            )
        ).scalars().all()
    )
    return rows


@router.get("/reports/{report_id}/artifacts/{artifact_id}/versions")
async def list_versions(
    report_id: str,
    artifact_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Walk the artifact's version chain for the report (newest-first)."""
    try:
        await _require_report(db, report_id, organization)

        artifact = await service.get(db, artifact_id)
        if artifact is None or str(artifact.report_id) != str(report_id):
            raise HTTPException(status_code=404, detail="Artifact not found for this report")

        chain = await _version_chain(db, report_id, artifact.mode)
        current_id = str(chain[0].id) if chain else None
        versions = [
            {
                "id": str(a.id),
                "version": a.version,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "is_current": str(a.id) == current_id,
                "mode": a.mode,
            }
            for a in chain
        ]
        return {"versions": versions}
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001 — fail-soft
        logger.warning(f"artifact_rewind list_versions failed: {e!r}")
        return {"versions": []}


@router.post("/reports/{report_id}/artifacts/{artifact_id}/restore")
async def restore_version(
    report_id: str,
    artifact_id: str,
    body: RestoreBody,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Make ``version_id`` the current/latest artifact by copying its content
    into a new row (mode-scoped to the artifact's version chain)."""
    await _require_report(db, report_id, organization)

    artifact = await service.get(db, artifact_id)
    if artifact is None or str(artifact.report_id) != str(report_id):
        raise HTTPException(status_code=404, detail="Artifact not found for this report")

    version = await service.get(db, body.version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Version not found")
    # The chosen version must belong to the same report + version chain (mode).
    if str(version.report_id) != str(report_id) or version.mode != artifact.mode:
        raise HTTPException(status_code=400, detail="Version does not belong to this artifact")

    try:
        new_artifact = await service.duplicate(db, str(version.id), str(current_user.id))
    except Exception as e:  # noqa: BLE001
        logger.warning(f"artifact_rewind restore failed: {e!r}")
        raise HTTPException(status_code=500, detail="Restore failed")

    if new_artifact is None:
        raise HTTPException(status_code=400, detail="Could not restore version")

    return {"ok": True, "artifact_id": str(new_artifact.id)}
