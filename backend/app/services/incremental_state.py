"""
Incremental-sync state helper — per-source "last synced" watermark
====================================================================

Tiny, connector-agnostic helper for persisting an incremental-sync marker
(e.g. the max ``updated_at``/``updated_on`` already loaded for a table) on a
``Connection``'s existing ``config`` JSON column — no new table/migration.

Used today by ``openproject_sync.py`` to remember, per data source, the
highest ``work_packages.updatedAt`` already pulled into the snapshot so the
next nightly sync can fetch only the delta.

Design: fail-soft (never raises, missing/malformed state reads as "no
marker"), pure in-memory mutation — the caller is responsible for
``db.commit()``-ing the session afterwards.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

_STATE_KEY = "incremental_state"


def get_marker(conn: Any, table: str) -> Optional[str]:
    """Best-effort read of the stored watermark for ``table``. ``None`` if absent."""
    try:
        cfg = getattr(conn, "config", None) or {}
        if not isinstance(cfg, dict):
            return None
        state = cfg.get(_STATE_KEY)
        if not isinstance(state, dict):
            return None
        entry = state.get(table)
        if not isinstance(entry, dict):
            return None
        val = entry.get("marker")
        return str(val) if val else None
    except Exception:
        logger.debug("incremental_state.get_marker failed", exc_info=True)
        return None


def set_marker(conn: Any, table: str, marker: str) -> bool:
    """Persist ``marker`` for ``table`` on the connection's ``config`` dict.

    In-memory mutation only — caller must ``db.commit()`` the session. Returns
    True on success, False (never raises) on any failure or an empty marker.
    """
    if not marker or str(marker).strip().lower() in ("nan", "none", "nat"):
        return False
    try:
        cfg = getattr(conn, "config", None)
        if not isinstance(cfg, dict):
            cfg = {}
        state = cfg.get(_STATE_KEY)
        if not isinstance(state, dict):
            state = {}
        state[table] = {"marker": str(marker)}
        cfg[_STATE_KEY] = state
        conn.config = cfg
        try:
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(conn, "config")
        except Exception:
            pass
        return True
    except Exception:
        logger.warning("incremental_state.set_marker failed", exc_info=True)
        return False
