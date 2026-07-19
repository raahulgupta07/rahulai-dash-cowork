"""
GLPI fetcher — REST API → pandas DataFrames (batch snapshot source)
===================================================================

Pulls a GLPI instance's tickets, users, entities, computers and reference items
over the GLPI REST API and returns one flat DataFrame per item type. The nightly
batch-sync feeds these into the local DuckDB snapshot; the agent queries the
snapshot, never the live instance.

Auth (batch service model): ONE service account authenticates the whole pull.
  * ``app_token`` — identifies the API client (GLPI "API client" config). Sent as
    the ``App-Token`` header on every request. Held in the connection config.
  * ``user_token`` — the service account's personal API token (GLPI user prefs →
    "Remote access keys"). Exchanged once via ``initSession`` for a short-lived
    ``session_token`` that carries the rest of the pull. Held in encrypted creds.
Per-user visibility is applied later at query time (Query Guard), not here.

GLPI specifics:
  * Base API = ``<base_url><api_path>`` where ``api_path`` defaults to
    ``/apirest.php`` (some installs use ``/glpi/apirest.php``).
  * ``initSession`` → ``{"session_token": "..."}``; header
    ``Authorization: user_token <user_token>`` + ``App-Token``.
  * List endpoint ``GET /<Itemtype>?range=a-b&expand_dropdowns=false`` returns a
    JSON array of flat dicts (dropdown FKs stay as ids like
    ``users_id_recipient`` — exactly what the row filter needs). Pagination via
    the ``range`` param; the ``Content-Range: a-b/total`` response header gives
    the total. ``expand_dropdowns=false`` keeps ids (not display names).
  * ``killSession`` releases the session at the end.

Fail-soft throughout: one failing item type returns nothing for that table and
never aborts the rest; a failed ``initSession`` yields ``{}``.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_DEFAULT_MAX_ROWS = 50_000
_PAGE = 100
_TIMEOUT = 60.0
_DEFAULT_API_PATH = "/apirest.php"

# (GLPI itemtype, snapshot table name). Table names are chosen to line up with
# the Query Guard's GLPI policy (tickets / users / user_emails).
_ITEMS: List[tuple] = [
    ("Ticket", "tickets"),
    ("User", "users"),
    ("UserEmail", "user_emails"),
    ("Entity", "entities"),
    ("Computer", "computers"),
    ("Group", "groups"),
    ("ITILCategory", "itil_categories"),
]


def _api_base(base_url: str, api_path: Optional[str]) -> str:
    base = (base_url or "").rstrip("/")
    path = (api_path or _DEFAULT_API_PATH).strip()
    if not path.startswith("/"):
        path = "/" + path
    return base + path.rstrip("/")


def _flatten(item: Dict[str, Any]) -> Dict[str, Any]:
    """GLPI item dict → flat row: keep scalars, drop nested objects/arrays."""
    row: Dict[str, Any] = {}
    if not isinstance(item, dict):
        return row
    for k, v in item.items():
        if v is None or isinstance(v, (str, int, float, bool)):
            row[k] = v
        # nested lists/dicts (rare with expand_dropdowns=false) are skipped
    return row


def _init_session(client: Any, api: str, app_token: str, user_token: str) -> Optional[str]:
    try:
        resp = client.get(
            api + "/initSession",
            headers={
                "Authorization": "user_token %s" % user_token,
                "App-Token": app_token,
            },
        )
        resp.raise_for_status()
        return (resp.json() or {}).get("session_token")
    except Exception:
        logger.warning("glpi: initSession failed", exc_info=True)
        return None


def _kill_session(client: Any, api: str, app_token: str, session_token: str) -> None:
    try:
        client.get(
            api + "/killSession",
            headers={"Session-Token": session_token, "App-Token": app_token},
        )
    except Exception:
        pass


def _parse_total(content_range: Optional[str]) -> Optional[int]:
    # "0-99/240" → 240
    if not content_range or "/" not in content_range:
        return None
    try:
        return int(content_range.rsplit("/", 1)[-1])
    except Exception:
        return None


def _get_item(
    client: Any, api: str, headers: Dict[str, str], itemtype: str, *, max_rows: int
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    start = 0
    url = api + "/" + itemtype
    while len(rows) < max_rows:
        end = start + _PAGE - 1
        try:
            resp = client.get(
                url,
                headers=headers,
                params={"range": "%d-%d" % (start, end), "expand_dropdowns": "false"},
            )
            # GLPI returns 200 (full) or 206 (partial); 400/416 when out of range.
            if resp.status_code in (400, 416):
                break
            resp.raise_for_status()
            batch = resp.json()
        except Exception:
            logger.warning("glpi: %s pull failed at %d", itemtype, start, exc_info=True)
            break
        if not isinstance(batch, list) or not batch:
            break
        for item in batch:
            rows.append(_flatten(item))
        total = _parse_total(resp.headers.get("Content-Range") or resp.headers.get("content-range"))
        if len(batch) < _PAGE:
            break
        if isinstance(total, int) and (start + _PAGE) >= total:
            break
        start += _PAGE
    return rows[:max_rows]


def fetch_glpi(
    base_url: str,
    app_token: str,
    user_token: str,
    *,
    api_path: Optional[str] = None,
    max_rows: int = _DEFAULT_MAX_ROWS,
    items: Optional[List[tuple]] = None,
) -> Dict[str, Any]:
    """Pull a GLPI instance → ``{table_name: DataFrame}``. Never raises."""
    import httpx
    import pandas as pd

    out: Dict[str, Any] = {}
    if not base_url or not app_token or not user_token:
        logger.warning("glpi: missing base_url / app_token / user_token")
        return out

    api = _api_base(base_url, api_path)
    specs = items or _ITEMS
    try:
        client = httpx.Client(
            timeout=_TIMEOUT, headers={"Accept": "application/json"}, follow_redirects=True
        )
    except Exception:
        logger.warning("glpi: httpx client init failed", exc_info=True)
        return out

    try:
        session_token = _init_session(client, api, app_token, user_token)
        if not session_token:
            return out
        headers = {"Session-Token": session_token, "App-Token": app_token}
        try:
            for itemtype, table in specs:
                rows = _get_item(client, api, headers, itemtype, max_rows=max_rows)
                if rows:
                    try:
                        out[table] = pd.DataFrame(rows)
                    except Exception:
                        logger.warning("glpi: frame build failed for %s", table, exc_info=True)
                logger.info("glpi: %s → %d rows", table, len(rows))
        finally:
            _kill_session(client, api, app_token, session_token)
    finally:
        try:
            client.close()
        except Exception:
            pass
    return out
