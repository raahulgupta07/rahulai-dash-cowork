"""
OpenProject fetcher — REST v3 → pandas DataFrames (batch snapshot source)
=========================================================================

Pulls an OpenProject Community instance's work packages, projects, users,
statuses, types and priorities over the REST API v3 and returns one flat
pandas DataFrame per entity. The nightly batch-sync job feeds these frames
into the local DuckDB snapshot (``bi_snapshot.write_dataframe``); the agent
then queries the snapshot, never the live instance.

Auth: API key via HTTP Basic — username ``apikey`` (literal), password = the
service account's API token (Community edition ships the full REST API; no
Enterprise licence needed). ONE read-only service token pulls everything; the
per-user visibility filter is applied later at query time (Query Guard), not
here.

Design rules (mirror ``connector_sampler`` / ``bi_snapshot``):
  * Fail-soft: every entity pull is independently guarded — one failing
    collection returns an empty frame, it never aborts the rest. The top-level
    ``fetch_openproject`` returns whatever it managed to pull.
  * Import-safe: ``httpx`` / ``pandas`` imported lazily inside functions.
  * Bounded: ``max_rows`` caps each collection (a snapshot is a bounded cache,
    not a full mirror). Pagination follows ``offset``/``pageSize`` until the
    collection's ``total`` or the cap is reached.
  * No wall-clock calls at import; ``_flatten_element`` is pure and unit-testable
    on a sample ``_embedded.elements`` payload without a live instance.

Response shape (OpenProject collections):
  { "_type": "Collection", "total": N, "count": C, "pageSize": P, "offset": O,
    "_embedded": { "elements": [ <resource>, ... ] } }
Each ``<resource>`` carries scalar props plus ``_links`` (related resources as
``{href, title}``) and sometimes ``_embedded`` (inlined relations). We keep the
scalars and lift each ``_links.<rel>`` into ``<rel>_id`` (trailing path segment
of the href) + ``<rel>`` (its title) — so ``assignee_id`` is available for the
per-user row filter.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Default per-collection bound. Override per call.
_DEFAULT_MAX_ROWS = 50_000
# OpenProject caps pageSize (commonly 200/1000 depending on config); 200 is safe.
_PAGE_SIZE = 200
_TIMEOUT = 60.0

# Collections we snapshot. (table_name, api_path). Order is not significant.
# work_packages first so a bounded pull spends its budget on the fact table.
_COLLECTIONS: List[tuple] = [
    ("work_packages", "/api/v3/work_packages"),
    ("projects", "/api/v3/projects"),
    ("users", "/api/v3/users"),
    ("statuses", "/api/v3/statuses"),
    ("types", "/api/v3/types"),
    ("priorities", "/api/v3/priorities"),
]

# _links relations worth lifting to columns on a work package (id + title).
# Everything else in _links (self, schema, watch, …) is navigational noise.
_LIFT_LINKS = (
    "project", "type", "status", "priority", "author", "assignee",
    "responsible", "parent", "version", "category",
)

# Collections that carry a reliable "last changed" timestamp field, usable as
# an incremental-sync watermark. Only work_packages qualifies today — the
# reference collections (projects/users/statuses/types/priorities) are small
# and always pulled in full. Extend this map (name -> field) to widen
# incremental coverage; anything absent here always falls back to a full pull.
_INCREMENTAL_TIMESTAMP_FIELD: Dict[str, str] = {
    "work_packages": "updatedAt",
}

# The non-incremental reference collections — small, no reliable timestamp,
# always pulled in full even when a work_packages delta pull runs.
REFERENCE_COLLECTIONS: List[tuple] = [
    c for c in _COLLECTIONS if c[0] not in _INCREMENTAL_TIMESTAMP_FIELD
]


def _href_id(href: Optional[str]) -> Optional[str]:
    """Trailing path segment of an OpenProject href → the resource id.

    ``/api/v3/users/42`` -> ``"42"``. Returns None for empty / templated
    (``{id}``) / non-id hrefs so a missing relation stays null.
    """
    if not href or not isinstance(href, str):
        return None
    seg = href.rstrip("/").rsplit("/", 1)[-1]
    if not seg or "{" in seg:
        return None
    return seg


def _flatten_element(el: Dict[str, Any]) -> Dict[str, Any]:
    """One OpenProject resource dict → a flat, snapshot-friendly row.

    Keeps scalar props (str/int/float/bool/None) verbatim. Formatted-text props
    (``{raw, html, format}``) collapse to their ``raw`` string. Each interesting
    ``_links.<rel>`` becomes ``<rel>_id`` (from the href) + ``<rel>`` (its title).
    Drops ``_type`` / ``_embedded`` / navigational links. Pure + fail-soft.
    """
    row: Dict[str, Any] = {}
    if not isinstance(el, dict):
        return row

    for k, v in el.items():
        if k in ("_type", "_embedded", "_links"):
            continue
        if v is None or isinstance(v, (str, int, float, bool)):
            row[k] = v
        elif isinstance(v, dict) and "raw" in v:
            # Formatted text object → keep the plain text.
            row[k] = v.get("raw")
        # else: nested object/array we don't flatten (kept out of the snapshot).

    links = el.get("_links") or {}
    if isinstance(links, dict):
        for rel in _LIFT_LINKS:
            link = links.get(rel)
            if not isinstance(link, dict):
                continue
            row["%s_id" % rel] = _href_id(link.get("href"))
            title = link.get("title")
            if title is not None:
                row[rel] = title
    return row


def _get_collection(
    client: Any,
    base_url: str,
    path: str,
    *,
    max_rows: int,
    page_size: int = _PAGE_SIZE,
) -> List[Dict[str, Any]]:
    """Fetch one OpenProject collection, following offset pagination.

    Returns a list of flattened rows (bounded by ``max_rows``). Fail-soft: any
    HTTP / parse error stops pagination and returns whatever was gathered.
    """
    rows: List[Dict[str, Any]] = []
    offset = 1  # OpenProject offset is 1-based (page number)
    url = base_url.rstrip("/") + path
    while len(rows) < max_rows:
        try:
            resp = client.get(
                url,
                params={"offset": offset, "pageSize": min(page_size, max_rows - len(rows))},
            )
            resp.raise_for_status()
            payload = resp.json()
        except Exception:
            logger.warning("openproject: collection %s pull failed at offset %d",
                           path, offset, exc_info=True)
            break
        elements = (((payload or {}).get("_embedded") or {}).get("elements")) or []
        if not elements:
            break
        for el in elements:
            rows.append(_flatten_element(el))
        total = payload.get("total")
        got = offset * page_size
        # Stop when we've paged past the reported total, or the page was short.
        if len(elements) < page_size:
            break
        if isinstance(total, int) and got >= total:
            break
        offset += 1
    return rows[:max_rows]


def _get_collection_since(
    client: Any,
    base_url: str,
    path: str,
    *,
    since_field: str,
    since_value: str,
    max_rows: int,
    page_size: int = _PAGE_SIZE,
) -> List[Dict[str, Any]]:
    """Fetch only rows newer than ``since_value``, newest-first, stopping early.

    Sorts the collection descending by ``since_field`` (OpenProject ``sortBy``
    query param) and pages until a row's timestamp is <= ``since_value`` or the
    bound is hit. Fail-soft: if the server ignores/rejects ``sortBy``, pagination
    still runs (bounded by ``max_rows``) — worst case is a larger-than-minimal
    pull, never an incorrect one, since every row is still individually merged
    by id downstream.
    """
    import json as _json

    rows: List[Dict[str, Any]] = []
    offset = 1
    url = base_url.rstrip("/") + path
    sort_param = _json.dumps([[since_field, "desc"]])
    while len(rows) < max_rows:
        try:
            resp = client.get(
                url,
                params={
                    "offset": offset,
                    "pageSize": min(page_size, max_rows - len(rows)),
                    "sortBy": sort_param,
                },
            )
            resp.raise_for_status()
            payload = resp.json()
        except Exception:
            logger.warning("openproject: incremental collection %s pull failed at offset %d",
                           path, offset, exc_info=True)
            break
        elements = (((payload or {}).get("_embedded") or {}).get("elements")) or []
        if not elements:
            break
        stop = False
        for el in elements:
            ts = el.get(since_field) if isinstance(el, dict) else None
            if ts is not None and str(ts) <= str(since_value):
                stop = True
                break
            rows.append(_flatten_element(el))
        if stop:
            break
        if len(elements) < page_size:
            break
        offset += 1
    return rows[:max_rows]


def fetch_openproject_incremental(
    base_url: str,
    api_token: str,
    *,
    since: Dict[str, str],
    max_rows: int = _DEFAULT_MAX_ROWS,
) -> Dict[str, Any]:
    """Pull only the collections that have both a usable timestamp field
    (``_INCREMENTAL_TIMESTAMP_FIELD``) and a marker in ``since`` (``{table_name:
    marker}``) — rows newer than their marker only.

    Returns ``{table_name: pandas.DataFrame}`` for entities that returned rows.
    Fail-soft: any error / no client / no qualifying collection → ``{}``. Never
    raises.
    """
    import httpx
    import pandas as pd

    out: Dict[str, Any] = {}
    if not base_url or not api_token or not since:
        return out

    try:
        client = httpx.Client(
            auth=("apikey", api_token),
            timeout=_TIMEOUT,
            headers={"Accept": "application/json"},
            follow_redirects=True,
        )
    except Exception:
        logger.warning("openproject: incremental httpx client init failed", exc_info=True)
        return out

    try:
        for name, path in _COLLECTIONS:
            field = _INCREMENTAL_TIMESTAMP_FIELD.get(name)
            marker = since.get(name)
            if not field or not marker:
                continue
            rows = _get_collection_since(
                client, base_url, path, since_field=field, since_value=marker, max_rows=max_rows
            )
            if rows:
                try:
                    out[name] = pd.DataFrame(rows)
                except Exception:
                    logger.warning("openproject: incremental frame build failed for %s", name,
                                   exc_info=True)
            logger.info("openproject: incremental %s → %d rows (since %s)", name, len(rows), marker)
    finally:
        try:
            client.close()
        except Exception:
            pass
    return out


def fetch_openproject(
    base_url: str,
    api_token: str,
    *,
    max_rows: int = _DEFAULT_MAX_ROWS,
    collections: Optional[List[tuple]] = None,
) -> Dict[str, Any]:
    """Pull an OpenProject instance → ``{table_name: DataFrame}``.

    Args:
        base_url: instance root, e.g. ``https://op.example.com``.
        api_token: the service account's API key (used as Basic-auth password
            with username ``apikey``).
        max_rows: per-collection bound.
        collections: override the default ``(name, path)`` set.

    Returns:
        ``{table_name: pandas.DataFrame}`` for each collection that returned
        rows. Empty collections are omitted. Never raises — a total failure
        yields ``{}``.
    """
    import httpx
    import pandas as pd

    out: Dict[str, Any] = {}
    if not base_url or not api_token:
        logger.warning("openproject: missing base_url or api_token")
        return out

    specs = collections or _COLLECTIONS
    try:
        client = httpx.Client(
            auth=("apikey", api_token),
            timeout=_TIMEOUT,
            headers={"Accept": "application/json"},
            follow_redirects=True,
        )
    except Exception:
        logger.warning("openproject: httpx client init failed", exc_info=True)
        return out

    try:
        for name, path in specs:
            rows = _get_collection(client, base_url, path, max_rows=max_rows)
            if rows:
                try:
                    out[name] = pd.DataFrame(rows)
                except Exception:
                    logger.warning("openproject: frame build failed for %s", name,
                                   exc_info=True)
            logger.info("openproject: %s → %d rows", name, len(rows))
    finally:
        try:
            client.close()
        except Exception:
            pass
    return out
