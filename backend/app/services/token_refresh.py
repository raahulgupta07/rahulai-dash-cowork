"""Long-lived Microsoft sign-in — persist rotated refresh tokens + proactive sweep.

A per-user Power BI / Fabric sign-in stays valid up to the tenant's ~90-day
SLIDING inactivity window only if two things happen:

  (1) PERSIST ROTATION — every time a stored refresh_token is redeemed, Azure may
      issue a NEW (rotated) refresh_token. If we don't write it back to the
      encrypted ``Connection.credentials`` the stored token keeps aging toward the
      inactivity cap and eventually dies ("authentication failed"). ``persist_refresh_token``
      is the write-back, mirroring the device-code register path.

  (2) PROACTIVE SWEEP — ``sweep_refresh_tokens`` is a scheduled job that redeems
      every active per-user token on an interval (even when the connector is idle)
      and persists the rotation, so the sliding window never lapses.

Both are fully fail-soft and gated on the ``TOKEN_REFRESH`` hybrid flag.

For unattended / shared connectors that need NO per-user identity, the durable
alternative is a service principal (``powerbi`` / ``ms_fabric`` type, client_credentials) —
its token is re-minted from a stored secret on every connect and never expires.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Optional

from sqlalchemy import select

from app.models.connection import Connection
from app.settings.hybrid_flags import flags

logger = logging.getLogger("dash.token_refresh")

# Per-user connector types that hold a redeemable refresh_token.
_PER_USER_TYPES = ("powerbi_user", "ms_fabric", "ms_fabric_user")

# type -> device-code scope constant name (resolved lazily from powerbi_device_code).
_SCOPE_BY_TYPE = {
    "powerbi_user": "SCOPE_POWERBI",
    "ms_fabric": "SCOPE_FABRIC",
    "ms_fabric_user": "SCOPE_FABRIC",
}


def _flag_on() -> bool:
    try:
        return bool(getattr(flags, "TOKEN_REFRESH", False))
    except Exception:  # noqa: BLE001
        return False


async def persist_refresh_token(conn_id: str, new_refresh_token: Optional[str]) -> bool:
    """Write a rotated refresh_token back onto the encrypted ``Connection.credentials``.

    No-op (returns False) when the token is falsy or unchanged. Opens its own
    greenlet-safe session so it is safe to call from any context. NEVER raises.
    """
    if not new_refresh_token:
        return False
    try:
        from app.dependencies import async_session_maker

        async with async_session_maker() as db:
            conn = await db.get(Connection, str(conn_id))
            if conn is None:
                return False
            creds = conn.decrypt_credentials() or {}
            if creds.get("refresh_token") == new_refresh_token:
                return False  # nothing rotated
            creds["refresh_token"] = new_refresh_token
            conn.encrypt_credentials(creds)
            db.add(conn)
            await db.commit()
            logger.info("token_refresh: persisted rotated refresh_token for conn=%s", conn_id)
            return True
    except Exception as e:  # noqa: BLE001
        logger.warning("token_refresh: persist failed for conn=%s: %s", conn_id, e)
        return False


async def _stamp_status(conn_id: str, ok: bool, error: Optional[str] = None) -> None:
    """Record the last refresh outcome on ``Connection.config['token_refresh']`` so an
    admin can SEE which sign-ins are going stale (instead of a silent failure that only
    shows up as "authentication failed" days later). Own session, never raises."""
    try:
        from datetime import datetime, timezone

        from sqlalchemy.orm.attributes import flag_modified

        from app.dependencies import async_session_maker

        async with async_session_maker() as db:
            conn = await db.get(Connection, str(conn_id))
            if conn is None:
                return
            cfg = dict(conn.config or {})
            cfg["token_refresh"] = {
                "status": "ok" if ok else "failed",
                "error": None if ok else (error or "unknown")[:300],
                "at": datetime.now(timezone.utc).isoformat(),
            }
            conn.config = cfg
            flag_modified(conn, "config")  # JSON col — required or the mutation is dropped
            db.add(conn)
            await db.commit()
    except Exception as e:  # noqa: BLE001
        logger.warning("token_refresh: status stamp failed for conn=%s: %s", conn_id, e)


async def _refresh_one(db, conn: Connection) -> Optional[str]:
    """Redeem one connection's stored refresh_token and persist rotation.

    Returns one of: "rotated", "ok" (refreshed, no rotation), "skip", "fail".
    """
    ctype = str(getattr(conn, "type", "")).lower()
    scope_name = _SCOPE_BY_TYPE.get(ctype)
    if not scope_name:
        return "skip"
    try:
        creds = conn.decrypt_credentials() or {}
    except Exception as e:  # noqa: BLE001
        await _stamp_status(str(conn.id), False, f"decrypt failed: {e}")
        return "fail"
    refresh_token = creds.get("refresh_token")
    if not refresh_token:
        return "skip"
    tenant_id = creds.get("tenant_id") or "organizations"

    from app.services import powerbi_device_code as dc

    scope = getattr(dc, scope_name)
    try:
        res = await asyncio.to_thread(
            dc.refresh_to_access_token, tenant_id, refresh_token, scope
        )
    except Exception as e:  # noqa: BLE001
        logger.warning("token_refresh: redeem raised for conn=%s: %s", conn.id, e)
        await _stamp_status(str(conn.id), False, f"redeem raised: {e}")
        return "fail"
    if not (isinstance(res, dict) and res.get("ok")):
        await _stamp_status(str(conn.id), False, str((res or {}).get("error") or "redeem returned not-ok"))
        return "fail"
    rotated = res.get("refresh_token")
    if rotated and rotated != refresh_token:
        await persist_refresh_token(str(conn.id), rotated)
        await _stamp_status(str(conn.id), True)
        return "rotated"
    # No rotation, but a successful redeem still slides the inactivity window.
    await _stamp_status(str(conn.id), True)
    return "ok"


async def sweep_refresh_tokens() -> None:
    """Scheduled sweep — redeem every active per-user Microsoft token and persist
    rotation, keeping the ~90-day sliding window alive while connectors sit idle.

    Self-contained (own session), flag-gated, fully fail-soft — never raises.
    """
    try:
        from app.dependencies import async_session_maker
        from app.settings.hybrid_flags import load_overrides_from_db

        async with async_session_maker() as db:
            try:
                await load_overrides_from_db(db)
            except Exception:  # noqa: BLE001
                pass
            if not _flag_on():
                return

            conns = (await db.execute(
                select(Connection).where(
                    Connection.type.in_(_PER_USER_TYPES),
                    Connection.owner_user_id.isnot(None),
                )
            )).scalars().all()
            if not conns:
                return

            counts = {"rotated": 0, "ok": 0, "skip": 0, "fail": 0}
            for conn in conns:
                try:
                    outcome = await _refresh_one(db, conn)
                except Exception:  # noqa: BLE001
                    outcome = "fail"
                counts[outcome] = counts.get(outcome, 0) + 1

            logger.info(
                "token_refresh sweep: %d conns — %d rotated, %d refreshed, %d skipped, %d failed",
                len(conns), counts["rotated"], counts["ok"], counts["skip"], counts["fail"],
            )
    except Exception as e:  # noqa: BLE001
        logger.warning("token_refresh sweep: aborted: %s", e)
