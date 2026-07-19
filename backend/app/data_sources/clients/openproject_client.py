"""
OpenProject client — batch-synced, snapshot-backed (SQL shape)
==============================================================

OpenProject is a REST API, not a warehouse. Rather than fan out live HTTP per
question (slow + loads the source), this connector queries a LOCAL DuckDB
snapshot that ``services.openproject_sync`` refreshes nightly from the REST v3
API. So to the agent it looks and behaves like any SQL warehouse (``get_schemas``
/ ``execute_query``), but every read hits the local copy in milliseconds and the
live instance is untouched between syncs.

The service API token (held on the connection's encrypted credentials) is used
ONLY by the sync job and by ``test_connection`` (a live ping at setup). Per-user
row visibility is NOT enforced here — it is applied at query time by the Query
Guard, which rewrites the SQL to filter to the signed-in user's assigned rows.

Implementation: subclass ``DuckDBClient`` and point it at the per-data-source
snapshot file (``bi_snapshot._db_path``). The data source id arrives after
construction as ``_bow_data_source_id`` (stamped in ``construct_clients``), so
the snapshot path is resolved lazily at ``connect()`` time. Before the first
sync the file is absent → we open an empty ``:memory:`` db so queries return
empty instead of crashing.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

import duckdb

from app.data_sources.clients.duckdb_client import DuckDBClient


class OpenProjectClient(DuckDBClient):
    """Snapshot-backed OpenProject connector (see module docstring).

    Class name follows the dynamic import convention: ``openproject`` →
    ``Openproject`` → ``OpenprojectClient``. We register an explicit
    ``client_path`` so the exact class is used regardless of casing.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_token: str | None = None,
        max_rows: int | None = None,
        data_source_id: str | None = None,
        **kwargs,
    ):
        super().__init__()
        self.base_url = (base_url or "").rstrip("/")
        self.api_token = api_token
        self.max_rows = int(max_rows) if max_rows else None
        # May be None at construction; construct_clients stamps _bow_data_source_id
        # before any query runs, so connect() resolves the real id lazily.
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
                # Not synced yet → empty in-memory db (queries return empty, no crash).
                con = duckdb.connect(database=":memory:")
            yield con
        except Exception as e:
            raise RuntimeError(f"OpenProject snapshot connect failed: {e}")
        finally:
            try:
                if con is not None:
                    con.close()
            except Exception:
                pass

    def _is_direct_db_connection(self) -> bool:
        # The snapshot is a real DuckDB file → get_tables() lists BASE TABLEs.
        return True

    def test_connection(self):
        """Validate the service token against the LIVE instance (setup-time ping)."""
        import httpx

        if not self.base_url or not self.api_token:
            return {"success": False, "message": "base_url and api_token are required"}
        try:
            with httpx.Client(
                auth=("apikey", self.api_token),
                timeout=15.0,
                headers={"Accept": "application/json"},
                follow_redirects=True,
            ) as client:
                resp = client.get(self.base_url + "/api/v3/work_packages", params={"pageSize": 1})
                resp.raise_for_status()
            return {"success": True, "message": f"OpenProject reachable at {self.base_url}"}
        except Exception as e:
            return {"success": False, "message": f"OpenProject connection failed: {e}"}

    @property
    def description(self):
        return (
            f"OpenProject (batch-synced local snapshot of {self.base_url or 'the instance'}).\n"
            "Query the local copy with DuckDB SQL via execute_query. Tables:\n"
            "  work_packages — the fact table: id, subject, status, type, priority, "
            "startDate, dueDate, createdAt, assignee_id, assignee, project_id, project, author_id.\n"
            "  projects, users, statuses, types, priorities — dimensions.\n"
            "Rows are automatically filtered to the signed-in user's assigned work; "
            "do NOT add your own assignee filter.\n\n"
            "```python\n"
            'df = client.execute_query("SELECT status, count(*) AS n FROM work_packages GROUP BY status")\n'
            "```\n"
        )


# Compatibility alias for any name-derived resolver.
OpenprojectClient = OpenProjectClient
