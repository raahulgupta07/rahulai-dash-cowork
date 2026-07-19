"""Routes for Phase 5 Work-mode Projects (a user-created folder of files).

Org-scoped via the fork's auth dependencies, mirrors `routes/file_reference.py`
(same 404-no-leak / flag-gate style). Every handler is gated on
``flags.PROJECTS`` -> 404 when OFF (route mounted unconditionally, but the
feature is invisible until the flag is on).
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy import select, func, cast
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.user import User
from app.models.organization import Organization
from app.models.project import Project
from app.models.project_file_association import project_file_association
from app.models.file import File
from app.models.report import Report
from app.models.report_file_association import report_file_association
from app.models.work_task import WorkTask
from app.models.agent_memory import AgentMemory
from app.models.data_source import DataSource
from app.models.project_data_source_association import project_data_source_association

router = APIRouter(prefix="/projects", tags=["projects"])


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.PROJECTS)
    except Exception:
        return False


def _workspace_on() -> bool:
    # Project Folder workspace (plan P2): when on, the folder task list unifies
    # work_tasks with report-tasks. OFF -> reports only (byte-identical).
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.PROJECT_WORKSPACE)
    except Exception:
        return False


def _require_flag():
    if not _flag_on():
        # Feature off -> behave as if the route does not exist.
        raise HTTPException(status_code=404, detail="Not found")


def _require_workspace():
    # Project-memory REST (plan P3) is a workspace-only surface. When the
    # workspace flag is off, behave as if the route does not exist (byte-identical
    # to before the route was added).
    _require_flag()
    if not _workspace_on():
        raise HTTPException(status_code=404, detail="Not found")


# Folder instructions (plan P6) live as ONE reserved project-memory row so they
# reach the agent through the same recall path as folder notes, without a new
# table. Excluded from the human memory list by this key.
_INSTR_KEY = "__folder_instructions__"


def _project_dict(p: Project) -> dict:
    return {
        "id": p.id,
        "organization_id": p.organization_id,
        "name": p.name,
        "notes": p.notes,
        "created_by": p.created_by,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


def _file_dict(f: File) -> dict:
    return {
        "id": f.id,
        "filename": f.filename,
        "content_type": f.content_type,
    }


def _report_in_project(project_id: str):
    """Filter expr: reports whose ``config['project_id']`` == project_id.

    ``reports.config`` is a Postgres ``json`` column (not ``jsonb``) so we cast
    before the ``->>`` text-extract operator.
    """
    return cast(Report.config, JSONB).op("->>")("project_id") == str(project_id)


async def _project_file_count(db: AsyncSession, project_id: str) -> int:
    try:
        return int((await db.execute(
            select(func.count()).select_from(project_file_association).where(
                project_file_association.c.project_id == project_id,
            )
        )).scalar() or 0)
    except Exception:
        return 0


async def _get_owned_project(db: AsyncSession, project_id: str, org_id: str) -> Project:
    project = await db.get(Project, project_id)
    if not project or str(project.organization_id) != org_id or project.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=List[dict])
async def list_projects(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    if not _flag_on():
        return []
    rows = (await db.execute(
        select(Project).where(
            Project.organization_id == str(organization.id),
            Project.deleted_at.is_(None),
        ).order_by(Project.updated_at.desc())
    )).scalars().all()

    # Grouped file_count for all projects in one query (no N+1).
    counts: dict = {}
    ids = [p.id for p in rows]
    if ids:
        try:
            counts = {
                pid: int(n or 0)
                for pid, n in (await db.execute(
                    select(
                        project_file_association.c.project_id,
                        func.count(),
                    ).where(
                        project_file_association.c.project_id.in_(ids)
                    ).group_by(project_file_association.c.project_id)
                )).all()
            }
        except Exception:
            counts = {}

    out = []
    for p in rows:
        d = _project_dict(p)
        d["file_count"] = counts.get(p.id, 0)
        out.append(d)
    return out


@router.post("", response_model=dict)
async def create_project(
    name: str = Body(..., embed=True),
    notes: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    project = Project(
        organization_id=str(organization.id),
        name=name,
        notes=notes,
        created_by=str(current_user.id),
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return _project_dict(project)


@router.put("/{project_id}", response_model=dict)
async def update_project(
    project_id: str,
    name: Optional[str] = Body(None, embed=True),
    notes: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    project = await _get_owned_project(db, project_id, str(organization.id))
    if name is not None and name.strip():
        project.name = name.strip()
    if notes is not None:
        project.notes = notes
    await db.commit()
    await db.refresh(project)
    return _project_dict(project)


@router.get("/{project_id}", response_model=dict)
async def get_project(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    org_id = str(organization.id)
    project = await _get_owned_project(db, project_id, org_id)

    file_count = await _project_file_count(db, project_id)

    # task_count = reports belonging to this project (org-scoped, not deleted).
    task_count = 0
    try:
        task_count = int((await db.execute(
            select(func.count()).select_from(Report).where(
                Report.organization_id == org_id,
                Report.deleted_at.is_(None),
                _report_in_project(project_id),
            )
        )).scalar() or 0)
    except Exception:
        task_count = 0

    # output_count = files produced by those reports (via report_file_association).
    output_count = 0
    try:
        output_count = int((await db.execute(
            select(func.count(func.distinct(File.id)))
            .select_from(File)
            .join(report_file_association, report_file_association.c.file_id == File.id)
            .join(Report, Report.id == report_file_association.c.report_id)
            .where(
                Report.organization_id == org_id,
                Report.deleted_at.is_(None),
                File.deleted_at.is_(None),
                _report_in_project(project_id),
            )
        )).scalar() or 0)
    except Exception:
        output_count = 0

    d = _project_dict(project)
    d["file_count"] = file_count
    d["output_count"] = output_count
    d["task_count"] = task_count
    return d


@router.get("/{project_id}/files", response_model=List[dict])
async def list_project_files(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    await _get_owned_project(db, project_id, str(organization.id))
    rows = (await db.execute(
        select(File)
        .join(project_file_association, project_file_association.c.file_id == File.id)
        .where(
            project_file_association.c.project_id == project_id,
            File.deleted_at.is_(None),
        )
    )).scalars().all()
    return [_file_dict(f) for f in rows]


@router.post("/{project_id}/files", response_model=dict)
async def attach_project_file(
    project_id: str,
    file_id: str = Body(..., embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)

    f = await db.get(File, file_id)
    if not f or str(f.organization_id) != org_id or f.deleted_at is not None:
        # 404-no-leak: cross-org / missing file is just "not found".
        raise HTTPException(status_code=404, detail="File not found")

    existing = (await db.execute(
        select(project_file_association).where(
            project_file_association.c.project_id == project_id,
            project_file_association.c.file_id == file_id,
        )
    )).first()
    if not existing:
        await db.execute(project_file_association.insert().values(project_id=project_id, file_id=file_id))
        await db.commit()
    return _file_dict(f)


@router.get("/{project_id}/outputs", response_model=List[dict])
async def list_project_outputs(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Files PRODUCED by tasks in this project.

    Reports whose ``config['project_id']`` == project_id, then the files those
    reports produced (via ``report_file_association``). Fail-soft empty list.
    """
    _require_flag()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    try:
        rows = (await db.execute(
            select(File, report_file_association.c.report_id)
            .join(report_file_association, report_file_association.c.file_id == File.id)
            .join(Report, Report.id == report_file_association.c.report_id)
            .where(
                Report.organization_id == org_id,
                Report.deleted_at.is_(None),
                File.deleted_at.is_(None),
                _report_in_project(project_id),
            )
            .order_by(File.created_at.desc())
        )).all()
    except Exception:
        return []

    seen = set()
    out = []
    for f, report_id in rows:
        if f.id in seen:
            continue
        seen.add(f.id)
        out.append({
            "id": f.id,
            "filename": f.filename,
            "content_type": f.content_type,
            "created_at": f.created_at,
            "report_id": report_id,
        })
    return out


@router.get("/{project_id}/tasks", response_model=List[dict])
async def list_project_tasks(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Tasks belonging to this project (org-scoped, not deleted).

    Reports bound via ``config['project_id']``. When the Project Folder
    workspace flag is on, also fold in durable Work tasks (``work_tasks``)
    linked by their real ``project_id`` column, deduped so a Work task and the
    report it spawned show once. OFF -> reports only (byte-identical).
    """
    _require_flag()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    try:
        rows = (await db.execute(
            select(Report).where(
                Report.organization_id == org_id,
                Report.deleted_at.is_(None),
                _report_in_project(project_id),
            ).order_by(Report.updated_at.desc())
        )).scalars().all()
    except Exception:
        return []

    if not _workspace_on():
        return [
            {"id": r.id, "title": r.title, "status": r.status, "updated_at": r.updated_at}
            for r in rows
        ]

    # Workspace on: unify with work_tasks. A Work task carries richer state
    # (lane/autonomy) and, once running, a ``result_report_id`` pointing at the
    # report it drives — dedup on that so the report isn't listed twice.
    try:
        wts = (await db.execute(
            select(WorkTask).where(
                WorkTask.organization_id == org_id,
                WorkTask.project_id == str(project_id),
                WorkTask.deleted_at.is_(None),
            ).order_by(WorkTask.updated_at.desc())
        )).scalars().all()
    except Exception:
        wts = []

    bound = {w.result_report_id for w in wts if w.result_report_id}
    items = []
    for w in wts:
        items.append({
            "id": w.id,
            "kind": "work_task",
            "title": w.title or (w.prompt or "")[:80],
            "status": w.status,
            "updated_at": w.updated_at,
            "report_id": w.result_report_id,   # nav target once the report exists
            "lane": w.lane,
            "autonomy": w.autonomy,
        })
    for r in rows:
        if r.id in bound:
            continue  # already represented by its Work task
        items.append({
            "id": r.id,
            "kind": "report",
            "title": r.title,
            "status": r.status,
            "updated_at": r.updated_at,
            "report_id": r.id,
        })
    # newest first; updated_at may be None on fresh rows -> sort those last
    items.sort(key=lambda x: (x.get("updated_at") is not None, x.get("updated_at")), reverse=True)
    return items


@router.get("/{project_id}/memory", response_model=List[dict])
async def list_project_memory(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Folder-pinned agent memories for this project (approved, not deleted).

    These are the same rows the agent surfaces on a run inside this folder
    (``agent_memory.recall(project_id=)``). Newest first, fail-soft empty.
    """
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    try:
        rows = (await db.execute(
            select(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.project_id == str(project_id),
                AgentMemory.status == "approved",
                AgentMemory.deleted_at.is_(None),
                # the reserved folder-instructions row is shown in its own card
                (AgentMemory.mem_key.is_(None)) | (AgentMemory.mem_key != _INSTR_KEY),
            ).order_by(AgentMemory.updated_at.desc())
        )).scalars().all()
    except Exception:
        return []
    return [
        {
            "id": m.id,
            "mem_key": m.mem_key,
            "text": m.text,
            "updated_at": m.updated_at,
            "created_at": m.created_at,
        }
        for m in rows
    ]


@router.post("/{project_id}/memory", response_model=dict)
async def add_project_memory(
    project_id: str,
    text: str = Body(..., embed=True),
    mem_key: Optional[str] = Body(None, embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Pin a first-party note to this folder.

    Routes through ``agent_memory.write_memory`` with ``project_id`` set, which
    forces scope=project / status=approved / user_id NULL — so it surfaces on
    folder runs but never leaks into unrelated runs.
    """
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)

    body = (text or "").strip()
    if not body:
        raise HTTPException(status_code=422, detail="text is required")

    from app.ai.brain.agent_memory import write_memory
    mem_id = await write_memory(
        db,
        organization=organization,
        user=current_user,
        text=body,
        mem_key=(mem_key or None),
        project_id=str(project_id),
    )
    if not mem_id:
        raise HTTPException(status_code=500, detail="Could not save memory")

    m = await db.get(AgentMemory, mem_id)
    return {
        "id": m.id,
        "mem_key": m.mem_key,
        "text": m.text,
        "updated_at": m.updated_at,
        "created_at": m.created_at,
    }


@router.get("/{project_id}/data-sources", response_model=List[dict])
async def list_project_data_sources(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Data sources pinned to this project (org-scoped, not deleted).

    These bind automatically to a task run from the folder that names no source
    (``routes/tasks.py::_auto_pick_sources``). Fail-soft empty.
    """
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    try:
        rows = (await db.execute(
            select(DataSource)
            .join(
                project_data_source_association,
                project_data_source_association.c.data_source_id == DataSource.id,
            )
            .where(
                project_data_source_association.c.project_id == str(project_id),
                DataSource.organization_id == org_id,
                DataSource.deleted_at.is_(None),
            )
        )).scalars().all()
    except Exception:
        return []
    return [
        {"id": d.id, "name": d.name, "type": getattr(d, "type", None)}
        for d in rows
    ]


@router.post("/{project_id}/data-sources", response_model=dict)
async def pin_project_data_source(
    project_id: str,
    data_source_id: str = Body(..., embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Pin an org data source to this folder (idempotent, 404-no-leak)."""
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)

    d = await db.get(DataSource, data_source_id)
    if not d or str(d.organization_id) != org_id or d.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Data source not found")

    existing = (await db.execute(
        select(project_data_source_association).where(
            project_data_source_association.c.project_id == str(project_id),
            project_data_source_association.c.data_source_id == data_source_id,
        )
    )).first()
    if not existing:
        await db.execute(project_data_source_association.insert().values(
            project_id=str(project_id), data_source_id=data_source_id,
        ))
        await db.commit()
    return {"id": d.id, "name": d.name, "type": getattr(d, "type", None)}


@router.delete("/{project_id}/data-sources/{data_source_id}")
async def unpin_project_data_source(
    project_id: str,
    data_source_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Unpin a data source from this folder (org + project scoped)."""
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    await db.execute(project_data_source_association.delete().where(
        project_data_source_association.c.project_id == str(project_id),
        project_data_source_association.c.data_source_id == data_source_id,
    ))
    await db.commit()
    return {"success": True}


@router.delete("/{project_id}/memory/{mem_id}")
async def delete_project_memory(
    project_id: str,
    mem_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Soft-delete a folder memory (org + project scoped, 404-no-leak)."""
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)

    m = await db.get(AgentMemory, mem_id)
    if (
        not m
        or str(m.organization_id) != org_id
        or str(m.project_id or "") != str(project_id)
        or m.deleted_at is not None
    ):
        raise HTTPException(status_code=404, detail="Memory not found")

    from datetime import datetime
    m.deleted_at = datetime.utcnow()
    await db.commit()
    return {"success": True}


@router.get("/{project_id}/instructions", response_model=dict)
async def get_project_instructions(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Folder instructions — tone/format/rules the workforce follows here.

    Stored as one reserved project-memory row so it grounds every folder task
    via ``recall``. Returns ``{text}`` ("" when unset). Fail-soft.
    """
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)
    try:
        row = (await db.execute(
            select(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.project_id == str(project_id),
                AgentMemory.mem_key == _INSTR_KEY,
                AgentMemory.deleted_at.is_(None),
            ).order_by(AgentMemory.updated_at.desc())
        )).scalars().first()
    except Exception:
        row = None
    return {"text": (row.text if row else "")}


@router.put("/{project_id}/instructions", response_model=dict)
async def set_project_instructions(
    project_id: str,
    text: str = Body("", embed=True),
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """Upsert folder instructions. Empty text clears them."""
    _require_workspace()
    org_id = str(organization.id)
    await _get_owned_project(db, project_id, org_id)

    from datetime import datetime
    # soft-delete any prior reserved rows (single-value semantics)
    prior = (await db.execute(
        select(AgentMemory).where(
            AgentMemory.organization_id == org_id,
            AgentMemory.project_id == str(project_id),
            AgentMemory.mem_key == _INSTR_KEY,
            AgentMemory.deleted_at.is_(None),
        )
    )).scalars().all()
    for r in prior:
        r.deleted_at = datetime.utcnow()
    await db.commit()

    body = (text or "").strip()
    if not body:
        return {"text": ""}

    from app.ai.brain.agent_memory import write_memory
    await write_memory(
        db,
        organization=organization,
        user=current_user,
        text=body,
        mem_key=_INSTR_KEY,
        project_id=str(project_id),
    )
    return {"text": body}


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    project = await _get_owned_project(db, project_id, str(organization.id))
    from datetime import datetime
    project.deleted_at = datetime.utcnow()
    await db.commit()
    return {"success": True}
