"""Agent memory store — MemGPT-style deliberate page-in/out (vectorless).

`write_memory` stows an agent-authored memory; `recall` pages the most relevant
ones back. Personal scope is live (own scratchpad); project/org scope lands
'pending' and only surfaces once approved. Retrieval is Postgres full-text
(ts_rank) with a token-Jaccard fallback — NO embeddings (repo is vectorless).

Every function never raises into the caller — returns a safe default + logs.
"""
from __future__ import annotations

import logging
import uuid
from typing import List, Optional

from sqlalchemy import text as _sql

logger = logging.getLogger(__name__)

_VALID_SCOPES = ("personal", "project", "org", "user")

# --- per-user durable memory (HYBRID_USER_MEMORY, upstream #703) ------------
# scope='user' rows are the signed-in user's own durable facts/preferences,
# keyed (organization_id, user_id), always status='approved' (own data, no
# review gate). Bounded so the injected block + the store stay small.
USER_MEMORY_CAP = 50            # max live entries per (org, user)
USER_MEMORY_TEXT_MAX = 2000     # per-entry char cap
USER_MEMORY_BLOCK_CHARS = 2000  # injected <user_memory> block cap


async def write_memory(
    db,
    *,
    organization,
    user=None,
    scope: str = "personal",
    text: str,
    mem_key: Optional[str] = None,
    data_source_id: Optional[str] = None,
    project_id: Optional[str] = None,
) -> Optional[str]:
    """Insert an agent memory. personal -> approved; project/org -> pending.

    hybrid Phase 6: when project_id is given the memory is pinned to a Work-mode
    project folder (scope='project') and lands APPROVED — it's a first-party
    per-project note, not an org-shared proposal, so it skips the review gate.

    Returns the new id, or None on failure / empty text.
    """
    try:
        body = (text or "").strip()
        if not body:
            return None
        sc = scope if scope in _VALID_SCOPES else "personal"
        org_id = str(getattr(organization, "id", None) or "")
        if not org_id:
            return None
        user_id = str(getattr(user, "id", None) or "") or None
        if project_id:
            # per-project folder memory: first-party, auto-approved
            sc = "project"
            status = "approved"
        else:
            if sc == "personal" and not user_id:
                # personal memory needs an owner; without one, hold for approval
                sc = "project"
            status = "approved" if sc == "personal" else "pending"

        from app.models.agent_memory import AgentMemory

        row = AgentMemory(
            id=str(uuid.uuid4()),
            organization_id=org_id,
            user_id=user_id if sc == "personal" else None,
            data_source_id=str(data_source_id) if data_source_id else None,
            project_id=str(project_id) if project_id else None,
            scope=sc,
            mem_key=(mem_key or None),
            text=body[:8000],
            status=status,
            source="agent",
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        return row.id
    except Exception:
        logger.exception("agent_memory.write_memory failed")
        try:
            await db.rollback()
        except Exception:
            pass
        return None


def _bitemporal_enabled() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.BITEMPORAL)
    except Exception:
        return False


def _visibility_clause(has_ds: bool, has_project: bool = False) -> str:
    # own approved personal OR approved shared (project/org). The ds restriction
    # is only added when a ds is given (avoids binding a bare NULL param, which
    # asyncpg can't type-infer).
    # Folder-pinned memories (project_id set, Phase 6) are visible ONLY via the
    # project branch below — never the generic shared branch — so a folder's
    # notes can't leak into unrelated runs. Legacy shared rows have project_id
    # NULL and keep surfacing exactly as before.
    shared = "scope IN ('project','org') AND status = 'approved' AND project_id IS NULL"
    if has_ds:
        shared += " AND (data_source_id = :ds OR data_source_id IS NULL)"
    inner = (
        "(scope = 'personal' AND user_id = :uid AND status = 'approved') "
        "OR (" + shared + ")"
    )
    # hybrid Phase 6: inside a Work project, also surface that project's own
    # approved folder memories (any user). Only added when a project is given.
    if has_project:
        inner += " OR (project_id = :project AND status = 'approved')"
    clause = (
        "organization_id = :org AND deleted_at IS NULL AND (" + inner + ")"
    )
    # Bi-temporal (HYBRID_BITEMPORAL): only currently-valid memories surface; a
    # superseded memory carries invalid_at. OFF -> clause is byte-identical.
    if _bitemporal_enabled():
        clause = "(" + clause + ") AND invalid_at IS NULL"
    return clause


async def recall(
    db,
    *,
    organization,
    query: Optional[str],
    user_id: Optional[str] = None,
    data_source_id: Optional[str] = None,
    project_id: Optional[str] = None,
    k: int = 5,
) -> List[dict]:
    """Return up to k relevant visible memories as [{mem_key, text}].

    FTS (ts_rank) first; if no FTS hits, fall back to token-Jaccard over recent
    visible rows. Never raises -> [].
    """
    try:
        org_id = str(getattr(organization, "id", None) or "")
        if not org_id:
            return []
        q = (query or "").strip()
        # bind uid as a non-null sentinel so the personal branch is typed; an
        # empty string never matches a real user id, so it's a safe no-match.
        params = {"org": org_id, "uid": str(user_id or ""), "k": int(k)}
        has_ds = bool(data_source_id)
        if has_ds:
            params["ds"] = str(data_source_id)
        has_project = bool(project_id)
        if has_project:
            params["project"] = str(project_id)
        vis = _visibility_clause(has_ds, has_project)

        dialect = db.bind.dialect.name if getattr(db, "bind", None) else ""
        rows = []
        if q and dialect == "postgresql":
            params["q"] = q
            sql = _sql(
                "SELECT mem_key, text FROM agent_memories WHERE " + vis +
                " AND to_tsvector('english', text) @@ plainto_tsquery('english', :q) "
                "ORDER BY ts_rank(to_tsvector('english', text), plainto_tsquery('english', :q)) DESC "
                "LIMIT :k"
            )
            rows = (await db.execute(sql, params)).fetchall()

        if not rows:
            # fallback: recent visible rows ranked by token-Jaccard (vectorless)
            recent = (
                await db.execute(
                    _sql(
                        "SELECT mem_key, text FROM agent_memories WHERE " + vis +
                        " ORDER BY created_at DESC LIMIT 200"
                    ),
                    params,
                )
            ).fetchall()
            if q and recent:
                try:
                    from app.ai.brain.query_cache_store import _tokens, _jaccard

                    qt = _tokens(q)
                    scored = sorted(
                        recent,
                        key=lambda r: _jaccard(qt, _tokens(r[1] or "")),
                        reverse=True,
                    )
                    rows = scored[: int(k)]
                except Exception:
                    rows = recent[: int(k)]
            else:
                rows = recent[: int(k)]

        return [{"mem_key": r[0] or "", "text": r[1] or ""} for r in rows]
    except Exception:
        logger.exception("agent_memory.recall failed")
        return []


# ---------------------------------------------------------------------------
# Per-user durable memory (HYBRID_USER_MEMORY, upstream #703)
#
# Thin wrappers over the same AgentMemory table with scope='user'. Own data ->
# always status='approved' (no review gate). Every function is fail-soft:
# returns a safe default + logs, never raises into the caller.
# ---------------------------------------------------------------------------


def _uid_org(organization, user):
    """Return (org_id, user_id) as strings, or (None, None) if either missing."""
    org_id = str(getattr(organization, "id", None) or "") or None
    user_id = str(getattr(user, "id", None) or "") or None
    if not org_id or not user_id:
        return None, None
    return org_id, user_id


async def count_user_memories(db, *, organization, user) -> int:
    try:
        from sqlalchemy import select, func
        from app.models.agent_memory import AgentMemory

        org_id, user_id = _uid_org(organization, user)
        if not org_id:
            return 0
        return int((await db.execute(
            select(func.count()).select_from(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.user_id == user_id,
                AgentMemory.scope == "user",
                AgentMemory.deleted_at.is_(None),
            )
        )).scalar() or 0)
    except Exception:
        logger.exception("agent_memory.count_user_memories failed")
        return 0


async def list_user_memories(db, *, organization, user) -> List[dict]:
    """Return the user's live memories as [{id, mem_key, text, created_at}]."""
    try:
        from sqlalchemy import select
        from app.models.agent_memory import AgentMemory

        org_id, user_id = _uid_org(organization, user)
        if not org_id:
            return []
        rows = (await db.execute(
            select(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.user_id == user_id,
                AgentMemory.scope == "user",
                AgentMemory.deleted_at.is_(None),
            ).order_by(AgentMemory.created_at.asc())
        )).scalars().all()
        return [
            {
                "id": r.id,
                "mem_key": r.mem_key or "",
                "text": r.text or "",
                "created_at": r.created_at,
            }
            for r in rows
        ]
    except Exception:
        logger.exception("agent_memory.list_user_memories failed")
        return []


async def write_user_memory(
    db,
    *,
    organization,
    user,
    text: str,
    mem_key: Optional[str] = None,
    replace_id: Optional[str] = None,
) -> dict:
    """Upsert one user memory.

    replace_id set + row found -> update it in place. Otherwise insert a new
    row, rejecting when the (org, user) store is already at USER_MEMORY_CAP so
    the model can act on a "memory full" result. Returns a dict:
      {success, status: saved|updated|full|empty|failed, id, message}
    """
    try:
        from sqlalchemy import select, func
        from app.models.agent_memory import AgentMemory

        body = (text or "").strip()[:USER_MEMORY_TEXT_MAX]
        if not body:
            return {"success": True, "status": "empty", "id": None,
                    "message": "Nothing to save (empty text)."}
        org_id, user_id = _uid_org(organization, user)
        if not org_id:
            return {"success": False, "status": "failed", "id": None,
                    "message": "Missing user/organization context."}

        key = (mem_key or None)
        if key:
            key = str(key)[:200]

        # Update path
        if replace_id:
            row = await db.get(AgentMemory, str(replace_id))
            if (
                row is not None
                and str(row.organization_id) == org_id
                and str(row.user_id or "") == user_id
                and row.scope == "user"
                and row.deleted_at is None
            ):
                row.text = body
                if key is not None:
                    row.mem_key = key
                await db.commit()
                await db.refresh(row)
                return {"success": True, "status": "updated", "id": row.id,
                        "message": "Updated your memory."}
            # replace_id didn't resolve -> fall through to insert

        # Insert path — enforce the cap.
        n = int((await db.execute(
            select(func.count()).select_from(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.user_id == user_id,
                AgentMemory.scope == "user",
                AgentMemory.deleted_at.is_(None),
            )
        )).scalar() or 0)
        if n >= USER_MEMORY_CAP:
            return {
                "success": True,
                "status": "full",
                "id": None,
                "message": (
                    f"Memory is full ({USER_MEMORY_CAP} entries). Delete or "
                    "consolidate an existing memory before adding a new one."
                ),
            }

        row = AgentMemory(
            id=str(uuid.uuid4()),
            organization_id=org_id,
            user_id=user_id,
            scope="user",
            mem_key=key,
            text=body,
            status="approved",
            source="user",
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        return {"success": True, "status": "saved", "id": row.id,
                "message": "Saved to your memory."}
    except Exception:
        logger.exception("agent_memory.write_user_memory failed")
        try:
            await db.rollback()
        except Exception:
            pass
        return {"success": False, "status": "failed", "id": None,
                "message": "Could not save the memory."}


async def delete_user_memory(db, *, organization, user, mem_id: str) -> bool:
    """Soft-delete one of the user's own memories. Returns True if removed."""
    try:
        from datetime import datetime
        from app.models.agent_memory import AgentMemory

        org_id, user_id = _uid_org(organization, user)
        if not org_id or not mem_id:
            return False
        row = await db.get(AgentMemory, str(mem_id))
        if (
            row is None
            or str(row.organization_id) != org_id
            or str(row.user_id or "") != user_id
            or row.scope != "user"
            or row.deleted_at is not None
        ):
            return False
        row.deleted_at = datetime.utcnow()
        await db.commit()
        return True
    except Exception:
        logger.exception("agent_memory.delete_user_memory failed")
        try:
            await db.rollback()
        except Exception:
            pass
        return False


async def clear_user_memories(db, *, organization, user) -> int:
    """Soft-delete all of the user's memories. Returns the count removed."""
    try:
        from datetime import datetime
        from sqlalchemy import select
        from app.models.agent_memory import AgentMemory

        org_id, user_id = _uid_org(organization, user)
        if not org_id:
            return 0
        rows = (await db.execute(
            select(AgentMemory).where(
                AgentMemory.organization_id == org_id,
                AgentMemory.user_id == user_id,
                AgentMemory.scope == "user",
                AgentMemory.deleted_at.is_(None),
            )
        )).scalars().all()
        now = datetime.utcnow()
        for r in rows:
            r.deleted_at = now
        if rows:
            await db.commit()
        return len(rows)
    except Exception:
        logger.exception("agent_memory.clear_user_memories failed")
        try:
            await db.rollback()
        except Exception:
            pass
        return 0


async def build_user_memory_block(
    db, *, organization, user, char_cap: int = USER_MEMORY_BLOCK_CHARS
) -> str:
    """Render the bounded <user_memory> block for planner injection, or "".

    Subordinate to org instructions by contract — the trailing note says so.
    Never raises.
    """
    try:
        mems = await list_user_memories(db, organization=organization, user=user)
        if not mems:
            return ""
        lines: List[str] = []
        used = 0
        for m in mems:
            txt = (m.get("text") or "").strip()
            if not txt:
                continue
            key = (m.get("mem_key") or "").strip()
            line = f"- {key + ': ' if key else ''}{txt}"
            if used + len(line) + 1 > char_cap:
                break
            lines.append(line)
            used += len(line) + 1
        if not lines:
            return ""
        return (
            "<user_memory>\n"
            + "\n".join(lines)
            + "\n</user_memory>\n"
            "(These are the current user's saved preferences. Organization "
            "instructions and explicit user requests take priority over these.)"
        )
    except Exception:
        logger.exception("agent_memory.build_user_memory_block failed")
        return ""
