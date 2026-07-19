"""Routes for per-user agent memory (HYBRID_USER_MEMORY, upstream #703).

The signed-in user's own durable facts/preferences, surfaced in the profile's
"Instructions & Memory" tab. Current-user scoped (no admin surface), org from
the fork's auth dependencies. Every handler is gated on ``flags.USER_MEMORY``
-> 404 when OFF (route mounted unconditionally, feature invisible until on),
mirroring routes/project.py.
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List

from app.dependencies import get_async_db, get_current_organization
from app.core.auth import current_user
from app.models.user import User
from app.models.organization import Organization
from app.ai.brain import agent_memory

router = APIRouter(prefix="/users/me/memories", tags=["user_memory"])


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(flags.USER_MEMORY)
    except Exception:
        return False


def _require_flag():
    if not _flag_on():
        raise HTTPException(status_code=404, detail="Not found")


def _mem_dict(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "mem_key": m.get("mem_key") or "",
        "text": m.get("text") or "",
        "created_at": m.get("created_at"),
    }


@router.get("", response_model=dict)
async def list_memories(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    items = await agent_memory.list_user_memories(
        db, organization=organization, user=user
    )
    return {
        "items": [_mem_dict(m) for m in items],
        "count": len(items),
        "cap": agent_memory.USER_MEMORY_CAP,
    }


@router.post("", response_model=dict)
async def add_memory(
    text: str = Body(..., embed=True),
    mem_key: Optional[str] = Body(None, embed=True),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    res = await agent_memory.write_user_memory(
        db, organization=organization, user=user, text=text, mem_key=mem_key
    )
    if res.get("status") == "full":
        raise HTTPException(status_code=409, detail=res.get("message"))
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message") or "Could not save.")
    return res


@router.put("/{mem_id}", response_model=dict)
async def update_memory(
    mem_id: str,
    text: str = Body(..., embed=True),
    mem_key: Optional[str] = Body(None, embed=True),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    res = await agent_memory.write_user_memory(
        db, organization=organization, user=user,
        text=text, mem_key=mem_key, replace_id=mem_id,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message") or "Could not update.")
    return res


@router.delete("/{mem_id}", response_model=dict)
async def delete_memory(
    mem_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    ok = await agent_memory.delete_user_memory(
        db, organization=organization, user=user, mem_id=mem_id
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"success": True, "id": mem_id}


@router.delete("", response_model=dict)
async def clear_memories(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_async_db),
    organization: Organization = Depends(get_current_organization),
):
    _require_flag()
    n = await agent_memory.clear_user_memories(
        db, organization=organization, user=user
    )
    return {"success": True, "removed": n}
