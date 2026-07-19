"""Dispatch / Scheduled page (flag HYBRID_DISPATCH_PAGE).

An org-wide view of every scheduled prompt across all agents/reports, plus
pause/resume. Reuses the EXISTING ``ScheduledPrompt`` model + ``scheduled_prompt_service``
+ APScheduler jobs — no new table. Pause/resume flips the model's ``is_active``
column (and (de)registers the APScheduler job) so a paused run does not fire.

All endpoints are org-scoped, admin-or-owner, and FAIL-SOFT — the list never
500s (returns ``{"runs": []}`` on error).
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.core.permission_resolver import resolve_permissions, FULL_ADMIN
from app.models.scheduled_prompt import ScheduledPrompt
from app.models.report import Report
from app.models.studio import Studio
from app.models.completion import Completion
from app.models.user import User
from app.models.organization import Organization
from app.services.scheduled_prompt_service import scheduled_prompt_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dispatch")


_DOW_NAMES = {
    "0": "Sun", "1": "Mon", "2": "Tue", "3": "Wed", "4": "Thu", "5": "Fri",
    "6": "Sat", "7": "Sun", "sun": "Sun", "mon": "Mon", "tue": "Tue",
    "wed": "Wed", "thu": "Thu", "fri": "Fri", "sat": "Sat",
}


def _cadence_label(cron_schedule: str) -> str:
    """Best-effort human label for a 5/6-field cron expression. Fail-soft."""
    try:
        if not cron_schedule:
            return "Custom schedule"
        parts = cron_schedule.split()
        if len(parts) == 6:
            _sec, minute, hour, day, month, dow = parts
        elif len(parts) == 5:
            minute, hour, day, month, dow = parts
        else:
            return cron_schedule

        def _hm() -> str:
            try:
                h = int(hour)
                m = int(minute)
                return f"{h:02d}:{m:02d}"
            except Exception:
                return f"{hour}:{minute}"

        if dow not in ("*", "?") and day in ("*", "?"):
            dows = ",".join(_DOW_NAMES.get(d.strip().lower(), d) for d in dow.split(","))
            return f"Every {dows} {_hm()}"
        if day not in ("*", "?"):
            return f"Monthly on day {day} at {_hm()}"
        if hour not in ("*", "?"):
            return f"Daily at {_hm()}"
        return f"Every hour at :{minute}"
    except Exception:
        return cron_schedule or "Custom schedule"


def _next_run_at(sp_id: str) -> Optional[str]:
    """APScheduler's computed next fire time for the run, if any. Fail-soft."""
    try:
        from app.core.scheduler import scheduler
        job = scheduler.get_job(scheduled_prompt_service._job_id(str(sp_id)))
        if job is not None and job.next_run_time is not None:
            return job.next_run_time.isoformat()
    except Exception:
        pass
    return None


async def _is_admin(db: AsyncSession, user: User, organization: Organization) -> bool:
    try:
        resolved = await resolve_permissions(db, str(user.id), str(organization.id))
        return FULL_ADMIN in resolved.org_permissions
    except Exception:
        return False


@router.get("/runs")
async def list_runs(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    """List every scheduled prompt in the org (across agents/reports).

    Admins see all; non-admins see only their own runs. FAIL-SOFT: any error
    returns an empty list rather than a 500.
    """
    try:
        is_admin = await _is_admin(db, current_user, organization)

        query = (
            select(ScheduledPrompt)
            .join(Report, ScheduledPrompt.report_id == Report.id)
            .where(Report.organization_id == organization.id)
            .where(ScheduledPrompt.deleted_at == None)  # noqa: E711
            .where(Report.deleted_at == None)  # noqa: E711
            .order_by(ScheduledPrompt.created_at.desc())
        )
        if not is_admin:
            query = query.where(ScheduledPrompt.user_id == current_user.id)

        rows = list((await db.execute(query)).scalars().all())
        if not rows:
            return {"runs": []}

        # Resolve report titles + studio names in bulk (fail-soft).
        report_ids = {str(sp.report_id) for sp in rows}
        reports = {}
        studio_name_by_report = {}
        try:
            r_rows = list(
                (await db.execute(select(Report).where(Report.id.in_(report_ids)))).scalars().all()
            )
            reports = {str(r.id): r for r in r_rows}
            studio_ids = {str(r.studio_id) for r in r_rows if getattr(r, "studio_id", None)}
            if studio_ids:
                s_rows = list(
                    (await db.execute(select(Studio).where(Studio.id.in_(studio_ids)))).scalars().all()
                )
                studios = {str(s.id): s for s in s_rows}
                for r in r_rows:
                    sid = getattr(r, "studio_id", None)
                    if sid and str(sid) in studios:
                        studio_name_by_report[str(r.id)] = studios[str(sid)].name
        except Exception:
            pass

        # Last completion status per run (fail-soft).
        last_status_by_sp = {}
        try:
            sp_ids = [str(sp.id) for sp in rows]
            c_rows = list(
                (
                    await db.execute(
                        select(Completion.scheduled_prompt_id, Completion.status, Completion.created_at)
                        .where(Completion.scheduled_prompt_id.in_(sp_ids))
                        .order_by(Completion.created_at.desc())
                    )
                ).all()
            )
            for sp_id, status, _created in c_rows:
                key = str(sp_id)
                if key not in last_status_by_sp:
                    last_status_by_sp[key] = status
        except Exception:
            pass

        runs = []
        for sp in rows:
            rid = str(sp.report_id)
            report = reports.get(rid)
            title = (getattr(report, "title", None) or "Untitled report") if report else "Untitled report"
            agent_name = studio_name_by_report.get(rid) or title
            runs.append(
                {
                    "id": str(sp.id),
                    "title": title,
                    "agent_name": agent_name,
                    "report_id": rid,
                    "cadence": sp.cron_schedule,
                    "schedule_label": _cadence_label(sp.cron_schedule),
                    "next_run_at": _next_run_at(str(sp.id)) if sp.is_active else None,
                    "last_run_at": sp.last_run_at.isoformat() if sp.last_run_at else None,
                    "last_status": last_status_by_sp.get(str(sp.id)),
                    "status": "active" if sp.is_active else "paused",
                }
            )
        return {"runs": runs}
    except Exception as e:  # noqa: BLE001 — never 500
        logger.warning(f"dispatch list_runs failed: {e!r}")
        return {"runs": []}


async def _load_owned_or_admin(
    db: AsyncSession, run_id: str, user: User, organization: Organization
):
    """Load an org-scoped run the caller may manage (owner or admin). Returns
    ``(sp, error_dict)`` — exactly one is non-None."""
    try:
        sp = (
            await db.execute(
                select(ScheduledPrompt)
                .join(Report, ScheduledPrompt.report_id == Report.id)
                .where(ScheduledPrompt.id == run_id)
                .where(Report.organization_id == organization.id)
                .where(ScheduledPrompt.deleted_at == None)  # noqa: E711
            )
        ).scalar_one_or_none()
        if sp is None:
            return None, {"ok": False, "error": "not_found"}
        if str(sp.user_id) != str(user.id) and not await _is_admin(db, user, organization):
            return None, {"ok": False, "error": "forbidden"}
        return sp, None
    except Exception as e:  # noqa: BLE001
        logger.warning(f"dispatch load run {run_id} failed: {e!r}")
        return None, {"ok": False, "error": "error"}


@router.post("/runs/{run_id}/pause")
async def pause_run(
    run_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    sp, err = await _load_owned_or_admin(db, run_id, current_user, organization)
    if err is not None:
        return err
    try:
        sp.is_active = False
        await db.commit()
        scheduled_prompt_service._remove_job(str(sp.id))
    except Exception as e:  # noqa: BLE001
        logger.warning(f"dispatch pause {run_id} failed: {e!r}")
        return {"ok": False, "error": "error"}
    return {"ok": True, "status": "paused"}


@router.post("/runs/{run_id}/resume")
async def resume_run(
    run_id: str,
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    sp, err = await _load_owned_or_admin(db, run_id, current_user, organization)
    if err is not None:
        return err
    try:
        sp.is_active = True
        await db.commit()
        scheduled_prompt_service._register_job(sp)
    except Exception as e:  # noqa: BLE001
        logger.warning(f"dispatch resume {run_id} failed: {e!r}")
        return {"ok": False, "error": "error"}
    return {"ok": True, "status": "active"}


# --- Auto-pause sweep (scheduler job, every 6h, flag-gated, fail-soft) --------

_STALE_DAYS = 30
_FAIL_STREAK = 3
_SUCCESS_STATUSES = {"success"}
_FAILED_STATUSES = {"error", "failed", "stopped", "sigkill", "cancelled", "canceled", "timeout"}


async def dispatch_autopause_sweep() -> int:
    """Pause active scheduled prompts that are STALE or repeatedly FAILING.

    A run is auto-paused when EITHER:
      * its last successful run is older than 30 days (or it has never
        succeeded and is itself older than 30 days), OR
      * its last 3 consecutive attempts (system replies) all failed.

    Self-gates on ``flags.DISPATCH_PAGE`` (cheap no-op when off). Opens its own
    session, leader-gated by the caller, and NEVER raises. Returns the number of
    runs paused.
    """
    try:
        from app.settings.hybrid_flags import flags
        if not flags.DISPATCH_PAGE:
            return 0
    except Exception:
        return 0

    from datetime import datetime, timedelta

    paused = 0
    try:
        from app.dependencies import async_session_maker

        cutoff = datetime.utcnow() - timedelta(days=_STALE_DAYS)

        async with async_session_maker() as db:
            active = list(
                (
                    await db.execute(
                        select(ScheduledPrompt)
                        .where(ScheduledPrompt.is_active == True)  # noqa: E712
                        .where(ScheduledPrompt.deleted_at == None)  # noqa: E711
                    )
                ).scalars().all()
            )
            for sp in active:
                try:
                    reason = None

                    # Recent system-reply completions for this run (newest first).
                    comps = list(
                        (
                            await db.execute(
                                select(Completion.status, Completion.created_at)
                                .where(Completion.scheduled_prompt_id == str(sp.id))
                                .where(Completion.role == "system")
                                .order_by(Completion.created_at.desc())
                                .limit(20)
                            )
                        ).all()
                    )

                    # Rule 1: 3 consecutive failed attempts.
                    if len(comps) >= _FAIL_STREAK:
                        last_n = comps[:_FAIL_STREAK]
                        if all((str(s).lower() in _FAILED_STATUSES) for s, _c in last_n):
                            reason = f"{_FAIL_STREAK} consecutive failed runs"

                    # Rule 2: no successful run within the stale window.
                    if reason is None:
                        last_success = next(
                            (c for s, c in comps if str(s).lower() in _SUCCESS_STATUSES),
                            None,
                        )
                        if last_success is not None:
                            if last_success < cutoff:
                                reason = f"last successful run older than {_STALE_DAYS} days"
                        else:
                            # Never succeeded — pause only if the run itself is old.
                            created = getattr(sp, "created_at", None)
                            if created is not None and created < cutoff:
                                reason = f"no successful run in {_STALE_DAYS} days"

                    if reason is not None:
                        sp.is_active = False
                        try:
                            scheduled_prompt_service._remove_job(str(sp.id))
                        except Exception:
                            pass
                        paused += 1
                        logger.info(f"dispatch auto-pause: run {sp.id} paused ({reason})")
                except Exception as inner:  # noqa: BLE001 — one bad run must not stop the sweep
                    logger.debug(f"dispatch auto-pause skip {getattr(sp, 'id', '?')}: {inner!r}")

            if paused:
                await db.commit()
    except Exception as e:  # noqa: BLE001 — never raise from a scheduled job
        logger.warning(f"dispatch_autopause_sweep failed: {e!r}")
        return 0

    return paused
