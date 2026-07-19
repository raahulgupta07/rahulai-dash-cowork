from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.dependencies import get_db
from typing import Optional
import os

from app.services.file_service import FileService
from app.schemas.file_schema import FileSchema, FileSchemaWithMetadata, FileSchemaWithCompletionId
from app.models.user import User
from app.models.file import File as FileModel
from app.core.auth import current_user
from app.models.organization import Organization
from app.dependencies import get_current_organization
from fastapi import Form
from app.core.permissions_decorator import requires_permission, requires_resource_permission
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_async_db
from app.models.report import Report
from app.ee.audit.service import audit_service

router = APIRouter(tags=["files"])
file_service = FileService()

@router.post("/files", response_model=FileSchema)
@requires_permission('manage_files')
async def upload_file(request: Request, file: UploadFile = File(...), report_id: Optional[str] = Form(None), data_source_id: Optional[str] = Form(None), current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    result = await file_service.upload_file(db, file, current_user, organization, report_id, data_source_id)
    try:
        await audit_service.log(
            db=db,
            organization_id=organization.id,
            action="file.uploaded",
            user_id=current_user.id,
            resource_type="file",
            resource_id=result.id,
            details={"filename": file.filename, "content_type": file.content_type, "data_source_id": data_source_id},
            request=request,
        )
    except Exception:
        pass
    # Silent session event (HYBRID_SESSION_EVENTS): a file was uploaded INTO a
    # report so the agent notices it next turn. No-op when the flag is off or the
    # upload isn't report-scoped.
    if report_id:
        try:
            from app.services.session_event_service import _session_events_enabled, SessionEventService
            if _session_events_enabled():
                _rep = (await db.execute(
                    select(Report).where(Report.id == report_id, Report.organization_id == organization.id)
                )).scalar_one_or_none()
                if _rep is not None:
                    from app.ai.context.session_events import FILE_UPLOADED
                    await SessionEventService.emit_safe(
                        db, report=_rep, kind=FILE_UPLOADED, user=current_user,
                        meta={"filename": file.filename, "file_id": str(result.id)},
                        target_type="file", target_id=str(result.id),
                    )
        except Exception:
            pass
    return result

@router.post("/data_sources/{data_source_id}/files", response_model=FileSchema)
@requires_resource_permission('data_source', 'manage')
async def upload_data_source_file(
    request: Request,
    data_source_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    result = await file_service.upload_file(db, file, current_user, organization, None, data_source_id)
    try:
        await audit_service.log(
            db=db,
            organization_id=organization.id,
            action="file.uploaded",
            user_id=current_user.id,
            resource_type="file",
            resource_id=result.id,
            details={"filename": file.filename, "content_type": file.content_type, "data_source_id": data_source_id},
            request=request,
        )
    except Exception:
        pass
    return result

@router.get("/data_sources/{data_source_id}/files", response_model=list[FileSchema])
@requires_resource_permission('data_source', 'view')
async def get_files_by_data_source(
    data_source_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    return await file_service.get_files_by_data_source(db, data_source_id, organization)

@router.delete("/data_sources/{data_source_id}/files/{file_id}")
@requires_resource_permission('data_source', 'manage')
async def remove_file_from_data_source(
    file_id: str,
    data_source_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    return await file_service.remove_file_from_data_source(db, file_id, data_source_id, organization, current_user)

@router.get("/reports/{report_id}/files", response_model=list[FileSchemaWithCompletionId])
@requires_permission('manage_files', model=Report)
async def get_files_by_report(report_id: str, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    return await file_service.get_files_by_report(db, report_id, organization)

@router.delete("/reports/{report_id}/files/{file_id}")
@requires_permission('manage_files', model=Report)
async def remove_file_from_report(file_id: str, report_id: str, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    # Capture the filename before removal so the session-event ledger reads
    # nicely (only when the feature is on).
    _fname = None
    try:
        from app.services.session_event_service import _session_events_enabled
        if _session_events_enabled():
            _f = (await db.execute(
                select(FileModel).where(FileModel.id == file_id, FileModel.organization_id == organization.id)
            )).scalar_one_or_none()
            _fname = getattr(_f, 'filename', None) if _f else None
    except Exception:
        _fname = None
    result = await file_service.remove_file_from_report(db, file_id, report_id, organization, current_user)
    # Silent session event (HYBRID_SESSION_EVENTS): a file was removed from the report.
    try:
        from app.services.session_event_service import _session_events_enabled, SessionEventService
        if _session_events_enabled():
            _rep = (await db.execute(
                select(Report).where(Report.id == report_id, Report.organization_id == organization.id)
            )).scalar_one_or_none()
            if _rep is not None:
                from app.ai.context.session_events import FILE_REMOVED
                await SessionEventService.emit_safe(
                    db, report=_rep, kind=FILE_REMOVED, user=current_user,
                    meta={"filename": _fname, "file_id": str(file_id)},
                    target_type="file", target_id=str(file_id),
                )
    except Exception:
        pass
    return result

@router.get("/files", response_model=list[FileSchemaWithMetadata])
@requires_permission('manage_files')
async def get_files(current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    return await file_service.get_files(db, organization)

@router.get("/files/{file_id}/content")
@requires_permission('manage_files')
async def get_file_content(file_id: str, request: Request, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    """Serve file content (for displaying images in chat)."""
    # file_id must be a UUID — reject anything else at the entry so the
    # parameter cannot smuggle path characters further down (Snyk python/PT).
    import uuid as _uuid
    try:
        _uuid.UUID(file_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=404, detail="File not found")

    stmt = select(FileModel).filter(FileModel.id == file_id, FileModel.organization_id == organization.id)
    result = await db.execute(stmt)
    file = result.scalar_one_or_none()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    if not file.path:
        raise HTTPException(status_code=404, detail="File content not found")

    # Path-traversal guard at the sink. Uploaded files (and tool outputs) are
    # always stored flat under uploads/files/, so rebuild the path to open from
    # the trusted root plus the sanitized basename. os.path.basename strips any
    # directory-traversal sequences, so a tampered DB value can never make
    # open() escape uploads/files/.
    safe_path = os.path.join(os.getcwd(), "uploads", "files", os.path.basename(file.path))
    if not os.path.exists(safe_path):
        raise HTTPException(status_code=404, detail="File content not found")

    try:
        await audit_service.log(
            db=db,
            organization_id=organization.id,
            action="file.downloaded",
            user_id=current_user.id,
            resource_type="file",
            resource_id=file_id,
            details={"filename": file.filename},
            request=request,
        )
    except Exception:
        pass

    # safe_path is verified above to live under uploads/ — read its bytes and
    # serve as an in-memory response so no path string is handed to a
    # framework file API.
    with open(safe_path, "rb") as _fh:
        content = _fh.read()
    return Response(
        content=content,
        media_type=file.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{file.filename}"',
        },
    )


async def _load_org_file(file_id: str, db: AsyncSession, organization: Organization) -> FileModel:
    """Load a File org-scoped, matching the /files/{id}/content pattern. 404s
    on a non-UUID id or a missing/other-org row."""
    import uuid as _uuid
    try:
        _uuid.UUID(file_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=404, detail="File not found")

    stmt = select(FileModel).filter(FileModel.id == file_id, FileModel.organization_id == organization.id)
    result = await db.execute(stmt)
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return file


@router.get("/files/{file_id}/preview/meta")
@requires_permission('manage_files')
async def get_file_preview_meta(file_id: str, request: Request, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    """Preview metadata: {"kind": "slides"|"pdf"|"sheet"|"none", "count": N, "filename": ...}.
    Renders + caches previews on first call (fail-soft — kind='none' on any error)."""
    from app.services.decks.deck_preview import ensure_previews
    file = await _load_org_file(file_id, db, organization)
    meta = ensure_previews(file)
    meta["filename"] = file.filename
    return meta


@router.get("/files/{file_id}/preview/sheet")
@requires_permission('manage_files')
async def get_file_preview_sheet(file_id: str, request: Request, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    """For xlsx/xls: {"sheets":[{name,columns,rows}]} (cap 200 rows × 40 cols, first 5 sheets).
    Non-xlsx → {"sheets": []}."""
    from app.services.decks.deck_preview import read_sheet_preview
    file = await _load_org_file(file_id, db, organization)
    return read_sheet_preview(file)


@router.get("/files/{file_id}/preview/{n}")
@requires_permission('manage_files')
async def get_file_preview_page(file_id: str, n: int, request: Request, current_user: User = Depends(current_user), db: AsyncSession = Depends(get_async_db), organization: Organization = Depends(get_current_organization)):
    """Serve the nth (1-based) cached preview PNG. Renders on first hit if not cached.
    404 if out of range or the file has no image preview."""
    from app.services.decks.deck_preview import ensure_previews, preview_png_path
    file = await _load_org_file(file_id, db, organization)

    meta = ensure_previews(file)
    count = meta.get("count", 0)
    if meta.get("kind") not in ("slides", "pdf", "doc", "sheet_img") or n < 1 or n > count:
        raise HTTPException(status_code=404, detail="Preview page not found")

    png_path = preview_png_path(str(file.id), n)
    if not os.path.exists(png_path):
        raise HTTPException(status_code=404, detail="Preview page not found")

    with open(png_path, "rb") as _fh:
        content = _fh.read()
    return Response(content=content, media_type="image/png")