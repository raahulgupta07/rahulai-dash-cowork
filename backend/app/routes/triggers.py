"""User-owned Triggers + the public inbound webhook (Automations page).

Port of upstream bagofwords PR #562, adapted to the hybrid fork. Everything is
gated behind ``flags.TRIGGERS`` (env ``HYBRID_TRIGGERS``, default OFF) → the
whole feature is invisible / 404 until the flag is on.

Two surfaces:
  1. Authenticated owner-scoped CRUD at ``/api/triggers`` — create (mints the
     HMAC signing secret, returned in plaintext exactly once), list, update
     (enable/disable/rename/rebind), delete.
  2. Public inbound ``POST /api/ext/trigger/{trigger_id}`` — an external system
     signs the raw request body with the trigger's secret (HMAC-SHA256, header
     ``X-Signature``) and we verify it, then spawn a completion exactly like the
     Telegram webhook (create/append a Report per ``target_report_mode``, run the
     bound Studio's agent, return ``{"ok": true, "report_id": ...}``). We ALWAYS
     return a 200-style JSON body on handled errors so external callers don't
     retry-storm; the only 401 is a bad/missing signature.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import secrets as _secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import current_user
from app.dependencies import get_async_db, get_current_organization
from app.models.organization import Organization
from app.models.trigger import Trigger
from app.models.user import User
from app.settings.hybrid_flags import flags

logger = logging.getLogger(__name__)

router = APIRouter(tags=["triggers"])

_VALID_MODES = {"per_run", "append"}


# --------------------------------------------------------------------------- #
# Schemas
# --------------------------------------------------------------------------- #
class TriggerCreate(BaseModel):
    name: str
    studio_id: Optional[str] = None
    target_report_mode: str = "per_run"
    target_report_id: Optional[str] = None
    enabled: bool = True


class TriggerUpdate(BaseModel):
    name: Optional[str] = None
    studio_id: Optional[str] = None
    target_report_mode: Optional[str] = None
    target_report_id: Optional[str] = None
    enabled: Optional[bool] = None


class TriggerOut(BaseModel):
    id: str
    name: str
    studio_id: Optional[str] = None
    target_report_mode: str
    target_report_id: Optional[str] = None
    enabled: bool
    webhook_path: str
    # Present ONLY in the create response (plaintext secret, shown once).
    secret: Optional[str] = None

    @classmethod
    def from_model(cls, t: Trigger, *, secret: Optional[str] = None) -> "TriggerOut":
        return cls(
            id=str(t.id),
            name=t.name,
            studio_id=t.studio_id,
            target_report_mode=t.target_report_mode,
            target_report_id=t.target_report_id,
            enabled=bool(t.enabled),
            webhook_path=f"/api/ext/trigger/{t.id}",
            secret=secret,
        )


def _require_flag():
    if not flags.TRIGGERS:
        raise HTTPException(status_code=404, detail="Not found")


# --------------------------------------------------------------------------- #
# Authenticated CRUD (owner-scoped)
# --------------------------------------------------------------------------- #
@router.post("/triggers", response_model=TriggerOut)
async def create_trigger(
    body: TriggerCreate,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()

    mode = body.target_report_mode if body.target_report_mode in _VALID_MODES else "per_run"
    if mode == "append" and not body.target_report_id:
        raise HTTPException(status_code=400, detail="append mode requires target_report_id")

    plaintext = _secrets.token_urlsafe(32)
    trigger = Trigger(
        organization_id=str(organization.id),
        owner_user_id=str(current_user.id),
        name=body.name,
        studio_id=body.studio_id,
        target_report_mode=mode,
        target_report_id=body.target_report_id,
        enabled=body.enabled,
    )
    trigger.set_secret(plaintext)
    db.add(trigger)
    await db.commit()
    await db.refresh(trigger)

    # Plaintext secret returned exactly once — never readable again.
    return TriggerOut.from_model(trigger, secret=plaintext)


@router.get("/triggers", response_model=List[TriggerOut])
async def list_triggers(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    res = await db.execute(
        select(Trigger)
        .where(
            Trigger.organization_id == str(organization.id),
            Trigger.owner_user_id == str(current_user.id),
            Trigger.deleted_at.is_(None),
        )
        .order_by(Trigger.created_at.desc())
    )
    return [TriggerOut.from_model(t) for t in res.scalars().all()]


async def _get_owned_trigger(db, trigger_id: str, current_user, organization) -> Trigger:
    res = await db.execute(
        select(Trigger).where(
            Trigger.id == trigger_id,
            Trigger.organization_id == str(organization.id),
            Trigger.owner_user_id == str(current_user.id),
            Trigger.deleted_at.is_(None),
        )
    )
    trigger = res.scalar_one_or_none()
    if trigger is None:
        raise HTTPException(status_code=404, detail="Trigger not found")
    return trigger


@router.put("/triggers/{trigger_id}", response_model=TriggerOut)
async def update_trigger(
    trigger_id: str,
    body: TriggerUpdate,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    trigger = await _get_owned_trigger(db, trigger_id, current_user, organization)

    if body.name is not None:
        trigger.name = body.name
    if body.studio_id is not None:
        trigger.studio_id = body.studio_id or None
    if body.target_report_mode is not None and body.target_report_mode in _VALID_MODES:
        trigger.target_report_mode = body.target_report_mode
    if body.target_report_id is not None:
        trigger.target_report_id = body.target_report_id or None
    if body.enabled is not None:
        trigger.enabled = body.enabled

    if trigger.target_report_mode == "append" and not trigger.target_report_id:
        raise HTTPException(status_code=400, detail="append mode requires target_report_id")

    await db.commit()
    await db.refresh(trigger)
    return TriggerOut.from_model(trigger)


@router.delete("/triggers/{trigger_id}", status_code=204)
async def delete_trigger(
    trigger_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    from datetime import datetime

    trigger = await _get_owned_trigger(db, trigger_id, current_user, organization)
    trigger.deleted_at = datetime.utcnow()
    await db.commit()


# --------------------------------------------------------------------------- #
# Public inbound webhook
# --------------------------------------------------------------------------- #
def _verify_signature(secret: str, raw_body: bytes, provided: Optional[str]) -> bool:
    """Constant-time HMAC-SHA256 verify over the RAW request body.

    Accepts either ``<hex>`` or ``sha256=<hex>`` forms in the signature header.
    """
    if not secret or not provided:
        return False
    provided = provided.strip()
    if provided.lower().startswith("sha256="):
        provided = provided[7:]
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


@router.post("/ext/trigger/{trigger_id}")
async def inbound_trigger(trigger_id: str, request: Request):
    """External inbound webhook → spawn a completion. Always 200 except bad sig."""
    if not flags.TRIGGERS:
        # 404-equivalent, but a 200 body so callers don't retry-storm.
        return {"ok": False, "error": "disabled"}

    raw_body = await request.body()
    signature = (
        request.headers.get("X-Signature")
        or request.headers.get("X-Hub-Signature-256")
        or request.query_params.get("signature")
    )

    # Own session so we never depend on request-scoped teardown timing. One
    # iteration only. We never raise inside the loop (a stray break-in-finally
    # would swallow it) — bad-signature sets a flag, we raise AFTER the loop.
    result: dict = {"ok": False, "error": "internal"}
    bad_signature = False
    async for db in get_async_db():
        try:
            res = await db.execute(
                select(Trigger).where(
                    Trigger.id == trigger_id,
                    Trigger.deleted_at.is_(None),
                )
            )
            trigger = res.scalar_one_or_none()
            if trigger is None:
                result = {"ok": False, "error": "not_found"}
            elif not _verify_signature(trigger.get_secret(), raw_body, signature):
                logger.warning("inbound_trigger: bad signature for trigger %s", trigger_id)
                bad_signature = True
            elif not trigger.enabled:
                result = {"ok": False, "error": "trigger_disabled"}
            else:
                report_id = await _run_trigger(db, trigger, raw_body)
                result = {"ok": True, "report_id": report_id}
        except Exception:  # noqa: BLE001
            logger.exception("inbound_trigger: handler failed for trigger %s", trigger_id)
            result = {"ok": False, "error": "internal"}
        break

    if bad_signature:
        # The ONLY hard reject — bad/missing HMAC signature.
        raise HTTPException(status_code=401, detail="Invalid signature")
    return result


async def _extract_prompt(raw_body: bytes) -> str:
    """Pull the question text out of the inbound payload (best-effort)."""
    import json

    try:
        data = json.loads(raw_body.decode() or "{}")
    except Exception:  # noqa: BLE001
        return ""
    if isinstance(data, dict):
        for key in ("prompt", "content", "text", "question", "message"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return ""


async def _run_trigger(db, trigger: Trigger, raw_body: bytes) -> Optional[str]:
    """Create/append a Report + run a completion; return the report id.

    Mirrors the Telegram webhook's in-app chat path: ReportService.create_report
    (or reuse an existing report for 'append') → CompletionService.create_completion.
    Runs as the trigger owner so the agent has a valid identity + data access.
    """
    from app.schemas.completion_v2_schema import CompletionCreate, PromptSchema
    from app.schemas.report_schema import ReportCreate
    from app.services.completion_service import CompletionService
    from app.services.data_source_service import DataSourceService
    from app.services.report_service import ReportService
    from app.models.organization import Organization as OrgModel
    from app.models.report import Report

    # Reload owner + org by PK in this fresh session (greenlet-safe).
    owner = await db.get(User, trigger.owner_user_id)
    if owner is None:
        logger.error("trigger %s: owner %s not found", trigger.id, trigger.owner_user_id)
        return None
    organization = await db.get(OrgModel, trigger.organization_id)
    if organization is None:
        logger.error("trigger %s: organization not found", trigger.id)
        return None
    if getattr(owner, "organization_id", None) is None:
        try:
            owner.organization_id = trigger.organization_id
        except Exception:  # noqa: BLE001
            pass

    prompt_text = await _extract_prompt(raw_body)
    if not prompt_text:
        prompt_text = f"Run automation: {trigger.name}"

    # Capture ids as strings up-front (avoid touching expired ORM after commit).
    studio_id = trigger.studio_id
    mode = trigger.target_report_mode
    target_report_id = trigger.target_report_id
    trigger_name = trigger.name

    report_id: Optional[str] = None

    if mode == "append" and target_report_id:
        existing = await db.get(Report, target_report_id)
        if existing is not None and existing.deleted_at is None:
            report_id = str(existing.id)

    if report_id is None:
        # per_run (or append with a missing target) → create a fresh report.
        try:
            data_sources = await DataSourceService().get_active_data_sources(db, organization, owner)
            data_source_ids = [str(ds.id) for ds in data_sources]
        except Exception:  # noqa: BLE001
            data_source_ids = []

        report = await ReportService().create_report(
            db=db,
            report_data=ReportCreate(
                title=f"Automation: {trigger_name}",
                data_sources=data_source_ids,
                studio_id=studio_id,
            ),
            current_user=owner,
            organization=organization,
        )
        await db.commit()
        report_id = str(report.id)

    await CompletionService().create_completion(
        db=db,
        report_id=report_id,
        completion_data=CompletionCreate(
            prompt=PromptSchema(
                content=prompt_text,
                widget_id=None,
                step_id=None,
                mentions=[
                    {"name": "MEMORY", "items": []},
                    {"name": "FILES", "items": []},
                    {"name": "DATA SOURCES", "items": []},
                ],
                platform="trigger",
            )
        ),
        current_user=owner,
        organization=organization,
        background=True,  # fire-and-forget; inbound caller just needs the report id
        external_user_id=str(getattr(owner, "id", "")),
        external_platform="trigger",
        external_channel_id=report_id,
    )

    return report_id
