"""
GLPI batch sync — REST pull → local DuckDB snapshot
===================================================

Mirrors ``openproject_sync``: wires ``glpi_fetcher`` (REST → DataFrames) into
``bi_snapshot`` (DataFrame → per-data-source DuckDB file). Uses the connection's
service credentials (``app_token`` in config, ``user_token`` in encrypted creds).
Per-user visibility is applied later by the Query Guard. Fail-soft throughout.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_CONN_TYPE = "glpi"


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(getattr(flags, "GLPI", False))
    except Exception:
        return False


def _parse_config(conn: Any) -> Dict[str, Any]:
    raw = getattr(conn, "config", None)
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            return json.loads(raw)
        except Exception:
            return {}
    return {}


def _pick_connection(data_source: Any) -> Optional[Any]:
    conns = getattr(data_source, "connections", None) or []
    for c in conns:
        if getattr(c, "type", None) == _CONN_TYPE:
            return c
    return conns[0] if conns else None


async def sync_glpi_data_source(db: Any, data_source: Any) -> Dict[str, Any]:
    """Pull one GLPI data source's items into its snapshot. Returns
    ``{ok, tables, rows, error}``. Never raises."""
    import asyncio

    from app.services.glpi_fetcher import fetch_glpi
    from app.services.speed import bi_snapshot

    ds_id = str(getattr(data_source, "id", "") or "")
    conn = _pick_connection(data_source)
    if conn is None:
        return {"ok": False, "tables": 0, "rows": 0, "error": "no connection"}

    cfg = _parse_config(conn)
    try:
        creds = conn.decrypt_credentials() or {}
    except Exception:
        creds = {}
    base_url = cfg.get("base_url")
    api_path = cfg.get("api_path")
    app_token = cfg.get("app_token") or creds.get("app_token")
    user_token = creds.get("user_token")
    max_rows = int(cfg.get("max_rows") or 50000)
    if not base_url or not app_token or not user_token:
        return {"ok": False, "tables": 0, "rows": 0, "error": "missing base_url/app_token/user_token"}

    try:
        frames = await asyncio.to_thread(
            fetch_glpi, base_url, app_token, user_token,
            api_path=api_path, max_rows=max_rows,
        )
    except Exception as exc:
        logger.warning("glpi sync: fetch failed ds=%s", ds_id, exc_info=True)
        return {"ok": False, "tables": 0, "rows": 0, "error": "fetch failed: %s" % exc}

    if not frames:
        return {"ok": False, "tables": 0, "rows": 0, "error": "no data pulled"}

    ts = time.time()
    written = 0
    rows = 0
    for name, df in frames.items():
        res = bi_snapshot.write_dataframe(ds_id, name, df, updated_at=ts)
        if res.get("ok"):
            written += 1
            rows += int(res.get("rows") or 0)
    logger.info("glpi sync ds=%s: %d tables, %d rows", ds_id, written, rows)
    return {
        "ok": written > 0,
        "tables": written,
        "rows": rows,
        "error": None if written > 0 else "no tables written",
    }


async def sweep_glpi_syncs() -> None:
    """Nightly: sync every GLPI data source. Own session, self-gated, fail-soft."""
    if not _flag_on():
        return
    try:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from app.dependencies import async_session_maker
        from app.models.data_source import DataSource
    except Exception:
        logger.warning("glpi sweep: imports failed", exc_info=True)
        return

    synced = 0
    try:
        async with async_session_maker() as db:
            try:
                result = await db.execute(
                    select(DataSource).options(selectinload(DataSource.connections))
                )
                sources = result.scalars().unique().all()
            except Exception:
                logger.warning("glpi sweep: source query failed", exc_info=True)
                return
            for ds in sources:
                conns = getattr(ds, "connections", None) or []
                if not any(getattr(c, "type", None) == _CONN_TYPE for c in conns):
                    continue
                res = await sync_glpi_data_source(db, ds)
                if res.get("ok"):
                    synced += 1
    except Exception:
        logger.warning("glpi sweep: failed", exc_info=True)
        return
    logger.info("glpi sweep: %d data source(s) synced", synced)
