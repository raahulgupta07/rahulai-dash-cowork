"""
Skill routes (Phase 6 — self-service Skills authoring/read)
===========================================================

"Save as skill" authoring + progressive-disclosure reads. Mirrors the route
conventions in ``app.routes.instruction`` (deps, auth, AppError/ErrorCode,
no ``/api`` prefix — main.py adds it; router registered in main.py by the
parent agent).

Gating (CLAUDE.md HARD RULE 4): every endpoint is gated by ``flags.SKILLS``
(env ``HYBRID_SKILLS``, default OFF). When the flag is off, ``GET /skills``
returns ``[]`` and every other endpoint raises AppError 404 (feature not
enabled), so a fresh deploy behaves exactly like upstream dash.

Non-live (HARD RULE 5): authoring lands a PERSONAL skill at ``status='draft'``;
promotion flips scope personal->org and resets status to 'draft' so an admin
must still activate it (the approval gate). Nothing here writes status='active'.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, List

from app.dependencies import get_async_db, get_current_organization
from app.errors import AppError, ErrorCode
from app.models.user import User
from app.models.organization import Organization
from app.core.auth import current_user
from app.core.permissions_decorator import requires_permission

router = APIRouter(tags=["skills"])


class InvokeSkillRequest(BaseModel):
    arguments: str = ""


class OptimizeSkillRequest(BaseModel):
    eval_suite_id: str | None = None
    case_ids: List[str] | None = None
    epochs: int = 3
    max_edits_per_epoch: int = 3


class OptimizeRequest(BaseModel):
    """Payload for the productized SkillOpt (Pareto) optimization job."""

    tasks: list | None = None
    frozen_model_id: str | None = None
    optimizer_model_id: str | None = None
    reps: int = 1


def _ensure_enabled() -> None:
    """Raise 404 (feature not enabled) unless flags.SKILLS is on."""
    from app.settings.hybrid_flags import flags

    if not flags.SKILLS:
        raise AppError(
            ErrorCode.FEATURE_LOCKED,
            "Skills are not enabled.",
            status_code=404,
        )


async def _is_admin(db: AsyncSession, user: User, organization: Organization) -> bool:
    """True when the user holds full_admin_access in this org. Degrades to False."""
    try:
        from app.core.permission_resolver import resolve_permissions, FULL_ADMIN

        resolved = await resolve_permissions(db, str(user.id), str(organization.id))
        return FULL_ADMIN in resolved.org_permissions
    except Exception:
        return False


async def _load_owned_skill(db: AsyncSession, skill_id: str, organization: Organization):
    """Load a non-deleted Skill scoped to this org by id, or None."""
    from sqlalchemy import select
    from app.models.skill import Skill

    stmt = (
        select(Skill)
        .where(
            Skill.id == skill_id,
            Skill.organization_id == str(organization.id),
            Skill.deleted_at.is_(None),
        )
        .limit(1)
    )
    return (await db.execute(stmt)).scalars().first()


def _serialize(skill: Any) -> dict:
    return {
        "id": str(skill.id),
        "name": skill.name,
        "description": skill.description,
        "scope": skill.scope,
        "status": skill.status,
        "category": skill.category,
        "skill_md": skill.skill_md,
        "owner_user_id": str(skill.owner_user_id) if skill.owner_user_id else None,
        "origin": getattr(skill, "origin", "manual") or "manual",
    }


# --------------------------------------------------------------------------- #
# READ: L1 catalog
# --------------------------------------------------------------------------- #
@router.get("/skills")
async def list_skills(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> List[dict]:
    """List skills visible to this user (L1 catalog). [] when flag off."""
    from app.ai.skills.loader import list_visible_skills

    return await list_visible_skills(
        db,
        organization_id=str(organization.id),
        user_id=str(current_user.id),
    )


# --------------------------------------------------------------------------- #
# READ: full SKILL.md body (L2) by id
# --------------------------------------------------------------------------- #
@router.get("/skills/{skill_id}")
async def get_skill(
    skill_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Load a single skill (full body) by id, scoped to this org."""
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")
    return _serialize(skill)


# --------------------------------------------------------------------------- #
# WRITE: author a DRAFT personal skill from a solved completion
# --------------------------------------------------------------------------- #
@router.post("/skills/from-completion/{completion_id}")
@requires_permission("create_reports")
async def create_skill_from_completion(
    completion_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Author a reusable SKILL.md draft from a solved completion.

    The new skill is PERSONAL + status='draft'. 404 if nothing was authored.
    """
    _ensure_enabled()

    from sqlalchemy import select
    from app.models.completion import Completion

    stmt = (
        select(Completion)
        .where(
            Completion.id == completion_id,
            Completion.report.has(organization_id=str(organization.id)),
        )
        .limit(1)
    )
    completion = (await db.execute(stmt)).scalars().first()
    if completion is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Completion not found.")

    # Resolve the org's small model for the one-shot authoring call.
    model = None
    try:
        from app.services.llm_service import LLMService

        model = await LLMService().get_default_model(
            db, organization, current_user, is_small=True
        )
    except Exception:
        model = None

    from app.services.skill_authoring import distill_skill_from_completion

    skill_id = await distill_skill_from_completion(
        db,
        completion=completion,
        user=current_user,
        organization=organization,
        model=model,
        origin="manual",
    )
    if not skill_id:
        raise AppError.not_found(
            ErrorCode.ENTITY_NOT_FOUND, "Could not author a skill from this completion."
        )

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Authored skill not found.")
    return _serialize(skill)


# --------------------------------------------------------------------------- #
# WRITE: INSTALL a pre-authored skill (paste SKILL.md [+ bundled files])
# --------------------------------------------------------------------------- #
class InstallSkillFile(BaseModel):
    path: str                     # relative, e.g. "scripts/rfm.py"
    kind: str = "reference"       # 'script' | 'reference' | 'asset'
    content: str = ""             # inline text


class InstallSkillRequest(BaseModel):
    name: str
    description: str
    skill_md: str                 # full SKILL.md body (L2)
    scope: str = "org"            # 'personal' | 'org' | 'global'
    category: str | None = "installed"
    allowed_tools: List[str] | None = None
    activate: bool = True         # land it active (usable now) vs draft
    files: List[InstallSkillFile] = []


class UniversalImportRequest(BaseModel):
    source_type: str                 # 'github' | 'url' | 'archive'
    repo_url: str | None = None
    skill_path: str | None = None
    url: str | None = None
    archive_b64: str | None = None
    github_token: str | None = None
    scope: str = "org"               # personal | org | global
    activate: bool = True
    review: bool = False             # force land as draft even if compatible


class BulkImportRequest(BaseModel):
    repo_url: str
    github_token: str | None = None
    scope: str = "org"
    activate: bool = True
    review: bool = False
    max_skills: int = 30


@router.post("/skills/install")
@requires_permission("create_reports")
async def install_skill(
    payload: InstallSkillRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Install a pre-authored skill directly (OWUI/Claude-style), instead of
    growing one from a completion. Creates a ``skills`` row (+ optional
    ``skill_files`` bundle for scripts/refs) so the agent can immediately
    auto-pick it (L1 catalog -> load_skill) or the user can force it via a
    ``<$skill:NAME>`` chat mention.

    Scope gate: 'org'/'global' installs require an org admin; 'personal' is
    self-service. Landing ``active`` (default) makes it visible to the agent
    at once; ``activate=False`` lands a draft awaiting /activate. Bundled
    ``script`` files only execute when HYBRID_SKILL_EXEC is also on.
    """
    _ensure_enabled()

    import json
    from app.models.skill import Skill
    from app.models.skill_file import SkillFile

    name = (payload.name or "").strip()
    description = (payload.description or "").strip()
    body = payload.skill_md or ""
    if not name or not description or not body.strip():
        raise AppError(
            ErrorCode.VALIDATION,
            "name, description and skill_md are all required.",
            status_code=422,
        )

    scope = (payload.scope or "org").lower()
    if scope not in ("personal", "org", "global"):
        raise AppError(
            ErrorCode.VALIDATION,
            "scope must be one of: personal, org, global.",
            status_code=422,
        )
    # org/global reach beyond the installer -> admin only.
    if scope in ("org", "global") and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(
            message="Only an org admin may install org/global skills."
        )

    status = "active" if payload.activate else "draft"

    skill = Skill(
        name=name,
        description=description,
        skill_md=body,
        scope=scope,
        category=payload.category or "installed",
        status=status,
        owner_user_id=str(current_user.id),
        organization_id=str(organization.id),
        origin="installed",
        allowed_tools=json.dumps(payload.allowed_tools) if payload.allowed_tools else None,
        user_invocable=True,
    )
    db.add(skill)
    await db.flush()  # assign skill.id before attaching files

    for f in payload.files or []:
        fp = (f.path or "").strip()
        if not fp:
            continue
        db.add(
            SkillFile(
                skill_id=str(skill.id),
                path=fp,
                kind=(f.kind or "reference"),
                content=f.content or "",
            )
        )

    # Mirror /activate: when landing active AND the optimizer index is in play,
    # supersede any prior current-active (org, scope, name) so uq_skill_current
    # can't collide. Gated on SKILL_OPTIMIZE (the index only matters then);
    # a fresh install has no prior so this is usually a no-op.
    if status == "active":
        from app.settings.hybrid_flags import flags

        if flags.SKILL_OPTIMIZE:
            from datetime import datetime, timezone
            from sqlalchemy import update

            now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
            await db.execute(
                update(Skill)
                .where(
                    Skill.organization_id == str(organization.id),
                    Skill.scope == scope,
                    Skill.name == name,
                    Skill.id != str(skill.id),
                    Skill.invalid_at.is_(None),
                    Skill.status == "active",
                )
                .values(invalid_at=now_naive, superseded_by=str(skill.id))
            )

    await db.commit()
    await db.refresh(skill)
    return _serialize(skill)


# --------------------------------------------------------------------------- #
# IMPORT: universal skill import (GitHub folder / URL / archive upload)
# ---------------------------------------------------------------------------
# Two endpoints share the staging service (app.services.skills.universal_import):
# PREVIEW stages the WHOLE skill folder into a temp dir, parses SKILL.md +
# compat-checks + lists files, then DELETES the temp dir (no DB write). IMPORT
# stages, compat-checks, then runs the existing importer to persist a Skill (+
# bundled files) and cleans up. Both are gated on flags.SKILLS AND
# flags.SKILL_UNIVERSAL_IMPORT. A won't-run or review-forced skill lands DRAFT.
# --------------------------------------------------------------------------- #
def _ensure_universal_import_enabled() -> None:
    """Raise 404 (feature not enabled) unless SKILL_UNIVERSAL_IMPORT is on."""
    from app.settings.hybrid_flags import flags

    if not flags.SKILL_UNIVERSAL_IMPORT:
        raise AppError.not_found(
            ErrorCode.FEATURE_LOCKED, "Universal skill import is not enabled."
        )


def _ensure_bulk_import_enabled() -> None:
    """Raise 404 (feature not enabled) unless SKILL_BULK_IMPORT is on."""
    from app.settings.hybrid_flags import flags

    if not flags.SKILL_BULK_IMPORT:
        raise AppError.not_found(
            ErrorCode.FEATURE_LOCKED, "Bulk skill import is not enabled."
        )


def _ensure_optimize_enabled() -> None:
    """Raise 404 (feature not enabled) unless SKILL_OPTIMIZE is on."""
    from app.settings.hybrid_flags import flags

    if not flags.SKILL_OPTIMIZE:
        raise AppError.not_found(
            ErrorCode.FEATURE_LOCKED, "Skill optimization is not enabled."
        )


def _classify_staged_file(rel_path: str) -> str:
    """Bucket a staged file into script | reference | asset by its top folder."""
    head = rel_path.replace("\\", "/").split("/", 1)[0].lower()
    if head == "scripts":
        return "script"
    if head in ("references", "reference", "docs"):
        return "reference"
    return "asset"


@router.post("/skills/import/preview")
@requires_permission("create_reports")
async def preview_universal_import(
    payload: UniversalImportRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Stage a skill source and return a NON-persistent preview.

    Fetches the whole skill folder into a temp dir, parses its SKILL.md name +
    description, runs a compatibility check, and lists the staged files — then
    removes the temp dir so nothing is written. Use this before /skills/import.
    """
    _ensure_enabled()
    _ensure_universal_import_enabled()

    import os
    import shutil

    from app.services.skills.universal_import import (
        stage_skill_source,
        compat_check,
        SkillImportError,
    )
    from app.ai.skills.frontmatter import extract_skill_fields

    try:
        staged_dir = await stage_skill_source(
            source_type=payload.source_type,
            repo_url=payload.repo_url,
            skill_path=payload.skill_path,
            url=payload.url,
            archive_b64=payload.archive_b64,
            github_token=payload.github_token,
        )
    except SkillImportError as e:
        raise AppError(ErrorCode.VALIDATION, str(e), status_code=422)

    try:
        # Parse SKILL.md name/description (best-effort).
        name = ""
        description = ""
        try:
            with open(os.path.join(staged_dir, "SKILL.md"), "r", encoding="utf-8") as fh:
                fields = extract_skill_fields(fh.read())
            name = (fields.get("name") or "").strip()
            description = (fields.get("description") or "").strip()
        except Exception:
            pass

        compat = compat_check(staged_dir)

        files: List[dict] = []
        for root, _dirs, filenames in os.walk(staged_dir):
            for fn in filenames:
                abs_path = os.path.join(root, fn)
                rel = os.path.relpath(abs_path, staged_dir)
                if rel.replace("\\", "/") == "SKILL.md":
                    continue
                files.append({"path": rel, "kind": _classify_staged_file(rel)})

        return {
            "name": name,
            "description": description,
            "files": files,
            "compat": compat,
        }
    finally:
        shutil.rmtree(staged_dir, ignore_errors=True)


@router.post("/skills/import")
@requires_permission("create_reports")
async def universal_import(
    payload: UniversalImportRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Import a skill from any source and PERSIST it (Skill + bundled files).

    Stages the whole skill folder, compat-checks it, then hands the temp dir to
    the existing importer. A won't-run or review-forced skill lands as a DRAFT
    for review instead of auto-activating broken code. org/global scope requires
    an org admin (personal is self-service).
    """
    _ensure_enabled()
    _ensure_universal_import_enabled()

    import shutil

    from app.services.skills.universal_import import (
        stage_skill_source,
        compat_check,
        SkillImportError,
    )
    from app.ai.skills.importer import import_skill_folder

    scope = (payload.scope or "org").lower()
    if scope not in ("personal", "org", "global"):
        raise AppError(
            ErrorCode.VALIDATION,
            "scope must be one of: personal, org, global.",
            status_code=422,
        )
    if scope in ("org", "global") and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(
            message="Only an org admin may import org/global skills."
        )

    try:
        staged_dir = await stage_skill_source(
            source_type=payload.source_type,
            repo_url=payload.repo_url,
            skill_path=payload.skill_path,
            url=payload.url,
            archive_b64=payload.archive_b64,
            github_token=payload.github_token,
        )
    except SkillImportError as e:
        raise AppError(ErrorCode.VALIDATION, str(e), status_code=422)

    try:
        compat = compat_check(staged_dir)
        status = (
            "active"
            if (payload.activate and not payload.review and compat["status"] != "wont_run")
            else "draft"
        )
        result = await import_skill_folder(
            db,
            organization_id=str(organization.id),
            owner_user_id=str(current_user.id),
            root_dir=staged_dir,
            scope=scope,
            status=status,
            category="imported",
        )
        return {**result, "status": status, "compat": compat}
    finally:
        shutil.rmtree(staged_dir, ignore_errors=True)


@router.post("/skills/import/bulk")
@requires_permission("create_reports")
async def bulk_import_skills(
    payload: BulkImportRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Install EVERY skill in a GitHub repo at once (marketplace bulk import).

    Walks the repo, stages each skill folder that has a SKILL.md, compat-checks
    each, then hands each temp dir to the existing importer. A won't-run or
    review-forced skill lands as a DRAFT. org/global scope requires an org admin
    (personal is self-service). Never fails the whole batch for one bad folder.
    """
    _ensure_enabled()
    _ensure_universal_import_enabled()
    _ensure_bulk_import_enabled()

    import shutil

    from app.services.skills.universal_import import (
        stage_all_skills_in_repo,
        compat_check,
        SkillImportError,
    )
    from app.ai.skills.importer import import_skill_folder

    scope = (payload.scope or "org").lower()
    if scope not in ("personal", "org", "global"):
        raise AppError(
            ErrorCode.VALIDATION,
            "scope must be one of: personal, org, global.",
            status_code=422,
        )
    if scope in ("org", "global") and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(
            message="Only an org admin may import org/global skills."
        )

    try:
        staged, found = await stage_all_skills_in_repo(
            repo_url=payload.repo_url,
            github_token=payload.github_token,
            max_skills=payload.max_skills,
        )
    except SkillImportError as e:
        raise AppError(ErrorCode.VALIDATION, str(e), status_code=422)

    imported: List[dict] = []
    failed: List[dict] = []
    for entry in staged:
        if entry.get("error"):
            failed.append({"path": entry["path"], "error": entry["error"]})
            continue
        d = entry["dir"]
        try:
            compat = compat_check(d)
            status = (
                "active"
                if (payload.activate and not payload.review and compat["status"] != "wont_run")
                else "draft"
            )
            result = await import_skill_folder(
                db,
                organization_id=str(organization.id),
                owner_user_id=str(current_user.id),
                root_dir=d,
                scope=scope,
                status=status,
                category="imported",
            )
            imported.append({**result, "status": status, "compat": compat, "path": entry["path"]})
        except (SkillImportError, FileNotFoundError, Exception) as e:
            failed.append({"path": entry["path"], "error": str(e)})
        finally:
            shutil.rmtree(d, ignore_errors=True)

    return {"count": found, "imported": imported, "failed": failed}


# --------------------------------------------------------------------------- #
# WRITE: promote a personal skill -> org scope (still draft = approval gate)
# --------------------------------------------------------------------------- #
@router.post("/skills/{skill_id}/promote")
async def promote_skill(
    skill_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Promote the caller's OWN personal skill to org scope.

    Sets scope='org' and resets status to 'draft' — org skills require an admin
    to activate them (the approval gate). Only the owner may promote.
    """
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    if skill.scope != "personal":
        raise AppError.bad_request(
            ErrorCode.VALIDATION, "Only a personal skill can be promoted."
        )

    if str(skill.owner_user_id or "") != str(current_user.id):
        raise AppError.forbidden(message="Only the owner may promote this skill.")

    skill.scope = "org"
    skill.status = "draft"  # never auto-activate; admin must approve org skills
    await db.commit()
    await db.refresh(skill)
    return _serialize(skill)


# --------------------------------------------------------------------------- #
# OPTIMIZE: productized SkillOpt (Pareto) loop — rollout / set-F1 / reflect /
# validation-gate, driven through the app's OWN OpenRouter provider. Launched as
# a background asyncio task; progress lands in a Redis job store (multi-worker
# safe) which the GET endpoint polls. Flag-gated by flags.SKILL_OPTIMIZE; the
# optimizer module is imported LAZILY so a missing/edited module never breaks
# import of this router. org/global skills require an org admin.
# --------------------------------------------------------------------------- #
async def _optimize_redis():
    """Reuse the confirmation-registry fail-soft Redis client (or None)."""
    from app.ai.tools.confirmation import _get_redis

    return await _get_redis()


@router.post("/skills/{skill_id}/optimize")
@requires_permission("create_reports")
async def optimize_skill_route(
    skill_id: str,
    payload: OptimizeRequest | None = None,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Kick off a SkillOpt (Pareto) optimization job. Returns a run_id to poll.

    Gated on SKILLS + SKILL_OPTIMIZE. org/global skills require an org admin. A
    ``run_id`` + queued state is written to Redis, then the loop runs as a
    fire-and-forget task streaming progress to ``skillopt:run:{run_id}``. Needs a
    ``REDIS_URL`` (the job store is the only cross-worker channel).
    """
    import os
    import asyncio
    from uuid import uuid4

    _ensure_enabled()
    _ensure_optimize_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    # org/global skills reach beyond the caller -> admin only.
    if (skill.scope or "personal") in ("org", "global") and not await _is_admin(
        db, current_user, organization
    ):
        raise AppError.forbidden(
            message="Only an org admin may optimize org/global skills."
        )

    if not os.environ.get("REDIS_URL"):
        raise AppError(
            ErrorCode.VALIDATION,
            "Skill optimization requires REDIS_URL (multi-worker job store).",
            status_code=422,
        )

    req = payload or OptimizeRequest()
    from app.ai.skills.optimizer import run_optimization, DEFAULT_PARETO_TASKS

    tasks = req.tasks or DEFAULT_PARETO_TASKS
    run_id = str(uuid4())

    # Seed the job record so the first poll never 404s, even before the task runs.
    client = await _optimize_redis()
    if client is not None:
        import json

        await client.set(
            f"skillopt:run:{run_id}",
            json.dumps({"status": "queued", "skill_id": str(skill.id), "run_id": run_id}),
            ex=86400,
        )

    asyncio.create_task(
        run_optimization(
            run_id=run_id,
            organization_id=str(organization.id),
            skill_id=str(skill.id),
            skill_md=skill.skill_md,
            tasks=tasks,
            frozen_model_id=req.frozen_model_id or "google/gemini-3.1-flash-lite",
            optimizer_model_id=req.optimizer_model_id or "anthropic/claude-sonnet-4.6",
            reps=req.reps,
        )
    )
    return {"run_id": run_id, "status": "queued"}


@router.get("/skills/{skill_id}/optimize/{run_id}")
@requires_permission("create_reports")
async def get_optimize_run(
    skill_id: str,
    run_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Read the current state of an optimization run from the Redis job store."""
    _ensure_enabled()
    _ensure_optimize_enabled()

    client = await _optimize_redis()
    raw = None
    if client is not None:
        raw = await client.get(f"skillopt:run:{run_id}")
    if raw is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Optimization run not found.")

    import json
    from starlette.responses import Response

    try:
        json.loads(raw)  # validate it is well-formed before returning
    except Exception:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Optimization run not found.")
    # The Redis value is already valid JSON. Pass it through verbatim instead of
    # returning a dict: the default response serializer emits LITERAL newlines
    # inside the skill markdown, producing JSON that JS `JSON.parse` rejects.
    return Response(content=raw, media_type="application/json")


@router.post("/skills/optimize/{run_id}/apply")
@requires_permission("create_reports")
async def apply_optimize_run(
    run_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Apply a finished optimization run's proposed SKILL.md as a NEW draft skill.

    Creates a brand-new ``status='draft'`` Skill (origin='auto') from the run's
    ``proposed_skill_md``; NEVER mutates the original skill. org/global scope
    (inherited from the original) requires an org admin.
    """
    _ensure_enabled()
    _ensure_optimize_enabled()

    client = await _optimize_redis()
    raw = None
    if client is not None:
        raw = await client.get(f"skillopt:run:{run_id}")
    if raw is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Optimization run not found.")

    import json

    try:
        result = json.loads(raw)
    except Exception:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Optimization run not found.")

    if result.get("status") != "done" or not result.get("proposed_skill_md"):
        raise AppError(
            ErrorCode.VALIDATION,
            "Optimization run is not complete or produced no skill.",
            status_code=422,
        )

    orig = await _load_owned_skill(db, str(result.get("skill_id") or ""), organization)
    if orig is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Original skill not found.")

    scope = orig.scope or "personal"
    if scope in ("org", "global") and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(
            message="Only an org admin may apply an optimized org/global skill."
        )

    proposed_md = result["proposed_skill_md"]

    # Prefer the optimized frontmatter's name/description; fall back to the orig.
    fm_name = ""
    fm_desc = ""
    try:
        from app.ai.skills.frontmatter import extract_skill_fields

        fields = extract_skill_fields(proposed_md)
        fm_name = (fields.get("name") or "").strip()
        fm_desc = (fields.get("description") or "").strip()
    except Exception:
        pass

    from app.models.skill import Skill

    # Always give the draft a DISTINCT name so it never collides with the original
    # (the optimized markdown usually keeps the same frontmatter `name`).
    _base = fm_name or orig.name
    _new_name = _base if _base.endswith("-optimized") else f"{_base}-optimized"

    new_skill = Skill(
        name=_new_name,
        description=fm_desc or (orig.description or f"{orig.name} (optimized)"),
        skill_md=proposed_md,
        scope=scope,
        category=orig.category,
        status="draft",
        owner_user_id=str(current_user.id),
        organization_id=str(organization.id),
        origin="auto",
        user_invocable=True,
    )
    db.add(new_skill)
    await db.commit()
    await db.refresh(new_skill)

    return {
        "skill_id": str(new_skill.id),
        "name": new_skill.name,
        "status": new_skill.status,
    }


# --------------------------------------------------------------------------- #
# ACTIVATE: promote a draft (e.g. optimizer-produced) skill to status='active'.
# BEFORE the flip, supersede any prior active version of the SAME logical key
# (org, scope, name) so the partial-unique index uq_skill_current
# (WHERE invalid_at IS NULL AND status='active') is never violated and the
# version timeline stays clean. Owner or org admin only.
# --------------------------------------------------------------------------- #
@router.post("/skills/{skill_id}/activate")
async def activate_skill(
    skill_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Activate a skill (status -> 'active'). Owner or org admin only.

    When ``flags.SKILL_OPTIMIZE`` is on, this first runs an INLINE supersede of
    any prior current active version of the same ``(organization_id, scope,
    name)`` (sets ``invalid_at`` + ``superseded_by`` on the old row) so the new
    active version does not collide with the ``uq_skill_current`` partial-unique
    index. The supersede is intentionally NOT routed through
    ``bitemporal.supersede_prior`` (which is gated on ``flags.BITEMPORAL``) —
    the partial index requires the supersede REGARDLESS of HYBRID_BITEMPORAL, so
    it is written inline and gated on ``flags.SKILL_OPTIMIZE``.
    """
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    is_owner = str(skill.owner_user_id or "") == str(current_user.id)
    if not is_owner and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(message="Only the owner or an admin may activate this skill.")

    from app.settings.hybrid_flags import flags

    # Supersede the PRIOR current active version of the same (org, scope, name)
    # BEFORE flipping this row to active, so the two never coexist at commit
    # time and collide on uq_skill_current. Gated on flags.SKILL_OPTIMIZE (NOT
    # on the bitemporal flag — the partial index demands this regardless). Cols
    # are TIMESTAMP WITHOUT TIME ZONE -> use NAIVE UTC.
    if flags.SKILL_OPTIMIZE:
        from datetime import datetime, timezone
        from sqlalchemy import update
        from app.models.skill import Skill

        now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.execute(
            update(Skill)
            .where(
                Skill.organization_id == skill.organization_id,
                Skill.scope == skill.scope,
                Skill.name == skill.name,
                Skill.id != skill.id,
                Skill.invalid_at.is_(None),
                Skill.status == "active",
            )
            .values(invalid_at=now_naive, superseded_by=str(skill.id))
        )

    skill.status = "active"
    await db.commit()
    await db.refresh(skill)
    return _serialize(skill)


@router.post("/skills/{skill_id}/deactivate")
async def deactivate_skill(
    skill_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Deactivate a skill (status -> 'disabled'). Owner or org admin only.

    Reversible: the sibling ``/activate`` sets ``status`` back to 'active'. A
    disabled skill is removed from the planner catalog (``list_visible_skills``
    filters ``status='active'``).
    """
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    is_owner = str(skill.owner_user_id or "") == str(current_user.id)
    if not is_owner and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(message="Only the owner or an admin may deactivate this skill.")

    skill.status = "disabled"
    await db.commit()
    await db.refresh(skill)
    return _serialize(skill)


# --------------------------------------------------------------------------- #
# INVOKE: resolve SKILL.md body + substitute args (explicit human-invoke path)
# --------------------------------------------------------------------------- #
@router.post("/skills/{skill_id}/invoke")
async def invoke_skill(
    skill_id: str,
    payload: InvokeSkillRequest,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Explicit human-invoke of a skill (Claude-Code ``/skill`` path).

    Resolves the SKILL.md body (frontmatter stripped) and substitutes the
    caller's ``arguments`` into it. Works even for skills the model cannot
    auto-invoke. Returns the ready-to-run prompt; it does not execute anything.
    """
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    # Honor user_invocable; treat None/missing as True (pre-migration rows).
    if getattr(skill, "user_invocable", True) is False:
        raise AppError.forbidden(message="This skill is not user-invocable.")

    arguments = payload.arguments or ""

    # Resolve body + substitute args; degrade to the raw SKILL.md best-effort.
    try:
        from app.ai.skills.frontmatter import parse_frontmatter
        from app.ai.skills.invocation import substitute_arguments

        fm, body = parse_frontmatter(skill.skill_md or "")
        prompt = substitute_arguments(body, arguments)
    except Exception:
        prompt = skill.skill_md or ""

    # Best-effort usage record (own session; never break the response).
    try:
        from app.ai.skills.loader import record_skill_use

        await record_skill_use(str(skill.id))
    except Exception:
        pass

    return {
        "id": str(skill.id),
        "name": skill.name,
        "prompt": prompt,
        "arguments": arguments,
    }


# --------------------------------------------------------------------------- #
# DELETE: soft-delete (owner or admin)
# --------------------------------------------------------------------------- #
@router.delete("/skills/{skill_id}")
async def delete_skill(
    skill_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> dict:
    """Soft-delete a skill (set deleted_at). Owner or org admin only."""
    _ensure_enabled()

    skill = await _load_owned_skill(db, skill_id, organization)
    if skill is None:
        raise AppError.not_found(ErrorCode.ENTITY_NOT_FOUND, "Skill not found.")

    is_owner = str(skill.owner_user_id or "") == str(current_user.id)
    if not is_owner and not await _is_admin(db, current_user, organization):
        raise AppError.forbidden(message="Only the owner or an admin may delete this skill.")

    from datetime import datetime

    skill.deleted_at = datetime.utcnow()
    await db.commit()
    return {"id": str(skill_id), "deleted": True}
