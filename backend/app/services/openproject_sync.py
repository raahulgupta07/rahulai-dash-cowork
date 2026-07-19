"""
OpenProject batch sync — REST pull → local DuckDB snapshot
==========================================================

Wires ``openproject_fetcher`` (REST v3 → DataFrames) into ``bi_snapshot``
(DataFrame → per-data-source DuckDB file). One entry point syncs a single data
source (used by "Sync now" + the nightly sweep); ``sweep_openproject_syncs`` is
the scheduler job that syncs every OpenProject data source in the org.

Uses the connection's SERVICE credentials (one read-only token pulls everything).
Per-user visibility is applied later at query time by the Query Guard, not here.
Fully fail-soft: never raises into the scheduler.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_CONN_TYPE = "openproject"


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(getattr(flags, "OPENPROJECT", False))
    except Exception:
        return False


def _incremental_flag_on() -> bool:
    """``flags.INCREMENTAL_SYNC`` — read via getattr so this stays fail-soft
    (and permanently OFF) even before that flag exists on ``hybrid_flags``."""
    try:
        from app.settings.hybrid_flags import flags
        return bool(getattr(flags, "INCREMENTAL_SYNC", False))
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
    """The OpenProject connection on a data source (first openproject-typed)."""
    conns = getattr(data_source, "connections", None) or []
    for c in conns:
        if getattr(c, "type", None) == _CONN_TYPE:
            return c
    return conns[0] if conns else None


async def _incremental_sync_work_packages(
    conn: Any, ds_id: str, base_url: str, api_token: str, max_rows: int
) -> Optional[Dict[str, Any]]:
    """Try a delta pull + merge for ``work_packages``.

    Returns ``{"work_packages": <merged DataFrame or None>}`` on a usable
    incremental path (``None`` value = delta had 0 new rows, nothing to
    rewrite), or plain ``None`` to tell the caller "fall back to a full pull"
    (no marker yet, no existing snapshot to merge onto, or the delta fetch
    failed). Fail-soft; never raises.
    """
    import asyncio

    from app.services.incremental_state import get_marker, set_marker
    from app.services.openproject_fetcher import fetch_openproject_incremental
    from app.services.speed import bi_snapshot

    marker = get_marker(conn, "work_packages")
    if not marker:
        return None

    try:
        delta = await asyncio.to_thread(
            fetch_openproject_incremental,
            base_url, api_token, since={"work_packages": marker}, max_rows=max_rows,
        )
    except Exception:
        logger.warning("openproject sync: incremental fetch failed ds=%s", ds_id, exc_info=True)
        return None

    delta_df = delta.get("work_packages")
    if delta_df is None or delta_df.empty:
        # No new rows since the marker — nothing to merge/rewrite.
        return {"work_packages": None}

    try:
        key = bi_snapshot.snapshot_key(ds_id, "work_packages")
        existing = bi_snapshot.query_snapshot(ds_id, 'SELECT * FROM "%s"' % key)
    except Exception:
        existing = None

    if existing is None or existing.empty or "id" not in existing.columns or "id" not in delta_df.columns:
        # No usable base to merge onto (no snapshot / no id column) — the
        # caller should fall back to a full pull instead of a partial one.
        return None

    try:
        import pandas as pd

        merged = pd.concat([existing, delta_df], ignore_index=True, sort=False)
        merged = merged.drop_duplicates(subset="id", keep="last")
    except Exception:
        logger.warning("openproject sync: incremental merge failed ds=%s", ds_id, exc_info=True)
        return None

    if "updatedAt" in delta_df.columns:
        try:
            new_marker = delta_df["updatedAt"].dropna().max()
            if new_marker is not None:
                set_marker(conn, "work_packages", str(new_marker))
        except Exception:
            logger.debug("openproject sync: marker advance failed ds=%s", ds_id, exc_info=True)

    return {"work_packages": merged}


async def sync_openproject_data_source(db: Any, data_source: Any) -> Dict[str, Any]:
    """Pull one OpenProject data source's collections into its snapshot.

    Full pull by default (today's behavior). When ``flags.INCREMENTAL_SYNC``
    is on AND a prior sync left a ``work_packages`` watermark, only the delta
    since that marker is fetched and MERGED (upsert by ``id``) into the
    existing snapshot instead of a full overwrite; the small reference
    collections (projects/users/statuses/types/priorities — no reliable
    timestamp field) still pull in full every run. Fail-soft at every step:
    flag off, no marker yet, no existing snapshot to merge onto, or any error
    on the incremental path all fall straight back to a full pull.

    Returns ``{ok, tables, rows, error}``. Never raises.
    """
    import asyncio

    from app.services.openproject_fetcher import (
        REFERENCE_COLLECTIONS,
        fetch_openproject,
    )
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
    api_token = creds.get("api_token")
    max_rows = int(cfg.get("max_rows") or 50000)
    if not base_url or not api_token:
        return {"ok": False, "tables": 0, "rows": 0, "error": "missing base_url/api_token"}

    frames: Dict[str, Any] = {}
    used_incremental = False

    if _incremental_flag_on():
        try:
            inc = await _incremental_sync_work_packages(conn, ds_id, base_url, api_token, max_rows)
        except Exception:
            logger.warning("openproject sync: incremental path errored ds=%s", ds_id, exc_info=True)
            inc = None
        if inc is not None:
            used_incremental = True
            wp = inc.get("work_packages")
            if wp is not None:
                frames["work_packages"] = wp
            try:
                other = await asyncio.to_thread(
                    fetch_openproject, base_url, api_token,
                    max_rows=max_rows, collections=REFERENCE_COLLECTIONS,
                )
                frames.update(other)
            except Exception:
                logger.warning("openproject sync: reference-table pull failed ds=%s", ds_id,
                               exc_info=True)

    if not used_incremental:
        try:
            frames = await asyncio.to_thread(
                fetch_openproject, base_url, api_token, max_rows=max_rows
            )
        except Exception as exc:
            logger.warning("openproject sync: fetch failed ds=%s", ds_id, exc_info=True)
            return {"ok": False, "tables": 0, "rows": 0, "error": "fetch failed: %s" % exc}

        if not frames:
            return {"ok": False, "tables": 0, "rows": 0, "error": "no data pulled"}

        # First-ever full pull (or a fallback one): seed the work_packages
        # watermark so the NEXT sync can go incremental. No-op unless the
        # flag is on — OFF stays byte-identical to today.
        if _incremental_flag_on() and "work_packages" in frames:
            try:
                from app.services.incremental_state import set_marker

                wp_df = frames["work_packages"]
                if "updatedAt" in getattr(wp_df, "columns", []):
                    new_marker = wp_df["updatedAt"].dropna().max()
                    if new_marker is not None:
                        set_marker(conn, "work_packages", str(new_marker))
            except Exception:
                logger.debug("openproject sync: marker seed failed ds=%s", ds_id, exc_info=True)

    if _incremental_flag_on():
        # Persist any marker change (seeded above or advanced inside the
        # incremental helper). No-op / harmless if nothing actually changed.
        try:
            db.add(conn)
            await db.commit()
        except Exception:
            logger.warning("openproject sync: marker commit failed ds=%s", ds_id, exc_info=True)
            try:
                await db.rollback()
            except Exception:
                pass

    ts = time.time()
    written = 0
    rows = 0
    for name, df in frames.items():
        res = bi_snapshot.write_dataframe(ds_id, name, df, updated_at=ts)
        if res.get("ok"):
            written += 1
            rows += int(res.get("rows") or 0)
    logger.info("openproject sync ds=%s: %d tables, %d rows (incremental=%s)",
                ds_id, written, rows, used_incremental)
    ok = written > 0 or used_incremental
    return {
        "ok": ok,
        "tables": written,
        "rows": rows,
        "error": None if ok else "no tables written",
    }


async def sweep_openproject_syncs() -> None:
    """Nightly: sync every OpenProject data source. Own session, self-gated, fail-soft."""
    if not _flag_on():
        return
    try:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        from app.dependencies import async_session_maker
        from app.models.data_source import DataSource
    except Exception:
        logger.warning("openproject sweep: imports failed", exc_info=True)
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
                logger.warning("openproject sweep: source query failed", exc_info=True)
                return
            for ds in sources:
                conns = getattr(ds, "connections", None) or []
                if not any(getattr(c, "type", None) == _CONN_TYPE for c in conns):
                    continue
                res = await sync_openproject_data_source(db, ds)
                if res.get("ok"):
                    synced += 1
    except Exception:
        logger.warning("openproject sweep: failed", exc_info=True)
        return
    logger.info("openproject sweep: %d data source(s) synced", synced)
