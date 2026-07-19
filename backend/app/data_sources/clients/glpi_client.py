"""
GLPI client — batch-synced, snapshot-backed (SQL shape)
=======================================================

Same design as ``openproject_client``: GLPI is a REST API, so rather than fan
out live HTTP per question we query a LOCAL DuckDB snapshot that
``services.glpi_sync`` refreshes nightly from the GLPI REST API. To the agent it
is a SQL warehouse; the live instance is untouched between syncs. The service
credentials (``app_token`` in config, ``user_token`` in encrypted credentials)
are used only by the sync job and ``test_connection``. Per-user visibility is
enforced at query time by the Query Guard (GLPI policy: filter ``tickets`` by
``users_id_recipient``).
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

import duckdb

from app.data_sources.clients.duckdb_client import DuckDBClient


class GlpiClient(DuckDBClient):
    """Snapshot-backed GLPI connector.

    ``glpi`` → ``Glpi`` → ``GlpiClient`` (dynamic import convention); an explicit
    ``client_path`` is registered regardless.
    """

    def __init__(
        self,
        base_url: str | None = None,
        app_token: str | None = None,
        user_token: str | None = None,
        api_path: str | None = None,
        max_rows: int | None = None,
        data_source_id: str | None = None,
        **kwargs,
    ):
        super().__init__()
        self.base_url = (base_url or "").rstrip("/")
        self.app_token = app_token
        self.user_token = user_token
        self.api_path = api_path or "/apirest.php"
        self.max_rows = int(max_rows) if max_rows else None
        self._ds_id = data_source_id

    def _resolve_ds_id(self) -> str:
        return str(self._ds_id or getattr(self, "_bow_data_source_id", "") or "")

    def _snapshot_path(self) -> str:
        from app.services.speed import bi_snapshot
        return bi_snapshot._db_path(self._resolve_ds_id())

    @contextmanager
    def connect(self) -> Generator[duckdb.DuckDBPyConnection, None, None]:
        con: duckdb.DuckDBPyConnection | None = None
        try:
            path = self._snapshot_path()
            if path and os.path.isfile(path):
                con = duckdb.connect(database=path, read_only=True)
            else:
                con = duckdb.connect(database=":memory:")
            yield con
        except Exception as e:
            raise RuntimeError(f"GLPI snapshot connect failed: {e}")
        finally:
            try:
                if con is not None:
                    con.close()
            except Exception:
                pass

    def _is_direct_db_connection(self) -> bool:
        return True

    def test_connection(self):
        """Validate the service credentials against the LIVE instance (initSession)."""
        import httpx

        if not self.base_url or not self.app_token or not self.user_token:
            return {"success": False, "message": "base_url, app_token and user_token are required"}
        api = self.base_url + (self.api_path if self.api_path.startswith("/") else "/" + self.api_path)
        api = api.rstrip("/")
        try:
            with httpx.Client(timeout=15.0, headers={"Accept": "application/json"}, follow_redirects=True) as client:
                resp = client.get(
                    api + "/initSession",
                    headers={
                        "Authorization": "user_token %s" % self.user_token,
                        "App-Token": self.app_token,
                    },
                )
                resp.raise_for_status()
                tok = (resp.json() or {}).get("session_token")
                if tok:
                    try:
                        client.get(api + "/killSession",
                                   headers={"Session-Token": tok, "App-Token": self.app_token})
                    except Exception:
                        pass
            return {"success": True, "message": f"GLPI reachable at {self.base_url}"}
        except Exception as e:
            return {"success": False, "message": f"GLPI connection failed: {e}"}

    @property
    def description(self):
        return (
            f"GLPI (batch-synced local snapshot of {self.base_url or 'the instance'}).\n"
            "Query the local copy with DuckDB SQL via execute_query. Tables:\n"
            "  tickets — the fact table: id, name, status, date, users_id_recipient "
            "(requester), users_id_lastupdater, entities_id, itilcategories_id, priority, urgency.\n"
            "  users, user_emails, entities, computers, groups, itil_categories — dimensions.\n"
            "Rows are automatically filtered to the signed-in user's tickets; do NOT add your "
            "own requester filter.\n\n"
            "```python\n"
            'df = client.execute_query("SELECT status, count(*) AS n FROM tickets GROUP BY status")\n'
            "```\n"
        )


# Compatibility aliases for name-derived resolvers.
GLPIClient = GlpiClient
