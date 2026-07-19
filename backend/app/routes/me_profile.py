"""Personal Profile usage-stats router (hybrid).

Serves the `/profile` page's usage dashboard: a single fail-soft read that
aggregates the signed-in user's own activity (tokens, streaks, a 52-week
heat-map, and a few "insights") scoped to the current user + their org.

Every sub-aggregation is wrapped in its own try/except and falls back to a
sensible default, so a broken column / empty table never fails the endpoint —
it always returns 200 with whatever it could compute. Mounted in main.py with
``prefix="/api"`` (paths declared bare → ``/me/profile-stats``).
"""
from datetime import datetime, timedelta, date
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import current_user
from app.dependencies import get_async_db, get_current_organization
from app.models.organization import Organization
from app.models.user import User

router = APIRouter(tags=["me"])


# Tokens per record = prompt + completion (see models/llm_usage_record.py).
def _token_expr():
    from app.models.llm_usage_record import LLMUsageRecord

    return func.coalesce(LLMUsageRecord.prompt_tokens, 0) + func.coalesce(
        LLMUsageRecord.completion_tokens, 0
    )


@router.get("/me/profile-stats")
async def get_profile_stats(
    current_user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
) -> Dict[str, Any]:
    uid = str(current_user.id)
    oid = str(organization.id)

    # Defaults — the shape the frontend renders even on a total failure.
    out: Dict[str, Any] = {
        "lifetime_tokens": 0,
        "peak_day_tokens": 0,
        "longest_task_seconds": 0,
        "current_streak": 0,
        "longest_streak": 0,
        "daily": [],
        "insights": {
            "most_used_model": None,
            "most_used_model_pct": 0,
            "skills_explored": 0,
            "total_skills_used": 0,
            "total_tasks": 0,
            "reports_created": 0,
            "fast_mode_used": False,
        },
        "most_used_skills": [],
    }

    from app.models.llm_usage_record import LLMUsageRecord

    tok = _token_expr()

    # --- lifetime_tokens ---------------------------------------------------- #
    try:
        r = await db.execute(
            select(func.coalesce(func.sum(tok), 0)).where(
                LLMUsageRecord.user_id == uid
            )
        )
        out["lifetime_tokens"] = int(r.scalar() or 0)
    except Exception:
        pass

    # --- peak_day_tokens (max daily sum) ------------------------------------ #
    try:
        day = func.date(LLMUsageRecord.created_at)
        sub = (
            select(func.sum(tok).label("t"))
            .where(LLMUsageRecord.user_id == uid)
            .group_by(day)
            .subquery()
        )
        r = await db.execute(select(func.coalesce(func.max(sub.c.t), 0)))
        out["peak_day_tokens"] = int(r.scalar() or 0)
    except Exception:
        pass

    # --- daily heat-map (last 371 days) + streaks --------------------------- #
    active_dates: List[date] = []
    try:
        day = func.date(LLMUsageRecord.created_at)
        since = datetime.utcnow() - timedelta(days=371)
        r = await db.execute(
            select(day.label("d"), func.sum(tok).label("t"))
            .where(LLMUsageRecord.user_id == uid)
            .where(LLMUsageRecord.created_at >= since)
            .group_by(day)
            .order_by(day)
        )
        by_day: Dict[str, int] = {}
        for d, t in r.all():
            if d is None:
                continue
            # d may come back as a date or an ISO string depending on driver.
            key = d.isoformat() if hasattr(d, "isoformat") else str(d)[:10]
            by_day[key] = int(t or 0)
            try:
                active_dates.append(
                    d if isinstance(d, date) else datetime.fromisoformat(key).date()
                )
            except Exception:
                pass
        today = datetime.utcnow().date()
        daily = []
        for i in range(371):
            dd = today - timedelta(days=370 - i)
            k = dd.isoformat()
            daily.append({"date": k, "tokens": by_day.get(k, 0)})
        out["daily"] = daily
    except Exception:
        pass

    # streaks computed in Python from the distinct active dates
    try:
        s = sorted(set(active_dates))
        longest = cur = 0
        prev = None
        for d in s:
            if prev is not None and (d - prev).days == 1:
                cur += 1
            else:
                cur = 1
            longest = max(longest, cur)
            prev = d
        # current streak: consecutive days ending today or yesterday
        current = 0
        if s:
            today = datetime.utcnow().date()
            if s[-1] in (today, today - timedelta(days=1)):
                current = 1
                for j in range(len(s) - 1, 0, -1):
                    if (s[j] - s[j - 1]).days == 1:
                        current += 1
                    else:
                        break
        out["current_streak"] = current
        out["longest_streak"] = longest
    except Exception:
        pass

    # --- longest_task_seconds ----------------------------------------------- #
    try:
        from app.models.work_task import WorkTask

        r = await db.execute(
            select(
                func.max(
                    func.extract(
                        "epoch", WorkTask.updated_at - WorkTask.created_at
                    )
                )
            )
            .where(WorkTask.created_by == uid)
            .where(WorkTask.status.in_(["done", "failed"]))
        )
        val = r.scalar()
        out["longest_task_seconds"] = int(val or 0)
    except Exception:
        pass

    # --- insights: most used model + pct ------------------------------------ #
    try:
        r = await db.execute(
            select(LLMUsageRecord.model_id, func.count().label("c"))
            .where(LLMUsageRecord.user_id == uid)
            .group_by(LLMUsageRecord.model_id)
            .order_by(func.count().desc())
        )
        rows = r.all()
        total = sum(int(c or 0) for _, c in rows)
        if rows and total > 0:
            top_model, top_c = rows[0]
            out["insights"]["most_used_model"] = top_model
            out["insights"]["most_used_model_pct"] = int(
                round(100 * int(top_c or 0) / total)
            )
    except Exception:
        pass

    # --- insights: total_tasks ---------------------------------------------- #
    try:
        from app.models.work_task import WorkTask

        r = await db.execute(
            select(func.count()).where(WorkTask.created_by == uid)
        )
        out["insights"]["total_tasks"] = int(r.scalar() or 0)
    except Exception:
        pass

    # --- insights: reports_created ------------------------------------------ #
    try:
        from app.models.report import Report

        r = await db.execute(
            select(func.count())
            .where(Report.user_id == uid)
            .where(Report.organization_id == oid)
        )
        out["insights"]["reports_created"] = int(r.scalar() or 0)
    except Exception:
        pass

    # --- insights + most_used_skills: skill usage (best-effort) ------------- #
    try:
        from app.models.skill_run import SkillRun
        from app.models.skill import Skill

        # total_skills_used = total runs by this user; skills_explored = distinct.
        r = await db.execute(
            select(
                func.count().label("runs"),
                func.count(func.distinct(SkillRun.skill_id)).label("distinct_skills"),
            ).where(SkillRun.owner_user_id == uid)
        )
        row = r.first()
        if row is not None:
            out["insights"]["total_skills_used"] = int(row[0] or 0)
            out["insights"]["skills_explored"] = int(row[1] or 0)

        # top-3 most-run skills (name + run count)
        r = await db.execute(
            select(Skill.name, func.count().label("runs"))
            .join(Skill, Skill.id == SkillRun.skill_id)
            .where(SkillRun.owner_user_id == uid)
            .group_by(Skill.name)
            .order_by(func.count().desc())
            .limit(3)
        )
        out["most_used_skills"] = [
            {"name": name, "runs": int(runs or 0)} for name, runs in r.all()
        ]
    except Exception:
        pass

    return out
