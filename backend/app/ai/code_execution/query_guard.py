"""
Query Guard — per-user row-level filter for batch-synced connectors
===================================================================

OpenProject / GLPI are batch-synced into ONE shared local DuckDB snapshot that
holds every user's rows. The per-user visibility that the live source would
enforce (via each user's token) is re-applied HERE, in Dash, by rewriting the
agent's SQL before it runs so it only sees the signed-in user's rows.

Two halves, deliberately split so the hot path never touches the DB:

  * ``resolve_row_filter(db, data_source, conn, current_user)`` — ASYNC, runs in
    ``construct_clients`` (has a DB session + the user). Resolves the signed-in
    user's source id (explicit membership override, else auto-derived by matching
    their email against the snapshot's ``users`` table) and the per-table filter
    column. Returns a small plain dict stamped onto the client as
    ``_bow_row_filter``. No SQL rewriting here.

  * ``apply_row_filter(client, sql)`` — SYNC, runs inside the code-exec query
    chokepoint (``QueryCapturingClientWrapper.execute_query``). Reads the
    pre-resolved spec off the client and rewrites ``sql`` with sqlglot to inject
    ``<table>.<col> = <user_value>`` into every scope that reads a guarded table.
    No DB, no network — just an AST rewrite.

FAIL-CLOSED. When the guard is enabled for a connector but we cannot establish
the user's identity, or the SQL can't be parsed to inject the filter safely, the
query is rewritten to return ZERO rows rather than leaking everyone's data. The
guard is OFF (pass-through) only for connectors that were never marked guarded,
or via an explicit ``unrestricted`` membership override (admin dashboards).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Connector client classes that carry per-user row filtering.
_GUARDED_CLIENTS = ("OpenProjectClient", "OpenprojectClient", "GlpiClient", "GLPIClient")

# Per-connector policy: which table→column carries the per-user id, and how to
# derive the signed-in user's source id from the snapshot (ordered candidates,
# each = (snapshot_table, email_column, id_column)). First match wins.
_POLICY_BY_TYPE = {
    "openproject": {
        "column_by_table": {"work_packages": "assignee_id"},
        # OpenProject /api/v3/users carries email + login directly on the row.
        "identity": [("users", "email", "id"), ("users", "login", "id")],
    },
    "glpi": {
        # GLPI Ticket requester. (Assignment is many-to-many via Ticket_User;
        # requester is the simplest 1:1 per-user field.)
        "column_by_table": {"tickets": "users_id_recipient"},
        # GLPI email lives in the UserEmail item (→ user_emails.users_id), so
        # match there first; fall back to the User login (users.name).
        "identity": [("user_emails", "email", "users_id"), ("users", "name", "id")],
    },
}


# ── async: resolve the per-user spec (DB side) ──────────────────────────────


def _flag_on() -> bool:
    try:
        from app.settings.hybrid_flags import flags
        return bool(getattr(flags, "QUERY_GUARD", False))
    except Exception:
        return False


async def _load_membership_config(db: Any, ds_id: str, current_user: Any) -> Optional[dict]:
    """The signed-in user's ``DataSourceMembership.config`` dict, or None."""
    if current_user is None or not ds_id:
        return None
    try:
        from sqlalchemy import select
        from app.models.data_source_membership import (
            DataSourceMembership, PRINCIPAL_TYPE_USER,
        )
        res = await db.execute(
            select(DataSourceMembership).where(
                DataSourceMembership.data_source_id == ds_id,
                DataSourceMembership.principal_type == PRINCIPAL_TYPE_USER,
                DataSourceMembership.principal_id == str(current_user.id),
            )
        )
        row = res.scalar_one_or_none()
        if row is not None and isinstance(row.config, dict):
            return row.config
    except Exception:
        logger.debug("query_guard: membership config load failed", exc_info=True)
    return None


def _sql_str_literal(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _derive_from_snapshot(ds_id: str, email: Optional[str], candidates: list) -> Optional[str]:
    """Auto-derive the user's source id by matching their email → a snapshot row.

    ``candidates`` = ordered ``(table, email_col, id_col)`` tuples (connector
    specific). First one that matches wins. Returns the id string, or None when
    no match (→ guard fails closed for that user). Read-only, fail-soft.
    """
    if not ds_id or not email or not candidates:
        return None
    try:
        from app.services.speed import bi_snapshot
    except Exception:
        return None
    lit = _sql_str_literal(email)
    for table, email_col, id_col in candidates:
        sql = (
            "SELECT %s AS _sid FROM %s "
            "WHERE lower(CAST(%s AS VARCHAR)) = lower(%s) LIMIT 1"
            % (id_col, table, email_col, lit)
        )
        try:
            df = bi_snapshot.query_snapshot(ds_id, sql)
        except Exception:
            continue
        try:
            if df is not None and len(df) > 0:
                return str(df.iloc[0]["_sid"])
        except Exception:
            continue
    return None


async def resolve_row_filter(
    db: Any, data_source: Any, conn: Any, current_user: Any
) -> Dict[str, Any]:
    """Compute the per-user filter spec for a guarded connector (see module doc).

    Returns ``{"enabled": False}`` when the guard flag is off or an explicit
    ``unrestricted`` override applies; otherwise
    ``{"enabled": True, "column_by_table": {...}, "user_value": <id|None>}``.
    A ``None`` ``user_value`` means "identity unknown" → ``apply_row_filter``
    denies all rows (fail-closed). Never raises.
    """
    if not _flag_on():
        return {"enabled": False}

    ds_id = str(getattr(data_source, "id", "") or "")
    ctype = str(getattr(conn, "type", "") or "").lower()
    policy = _POLICY_BY_TYPE.get(ctype, _POLICY_BY_TYPE["openproject"])
    column_by_table = dict(policy["column_by_table"])
    identity = list(policy["identity"])
    user_value: Optional[str] = None

    override = await _load_membership_config(db, ds_id, current_user)
    if override:
        if override.get("unrestricted") is True:
            # Explicit admin/service bypass — sees all rows.
            return {"enabled": False}
        cbt = override.get("column_by_table")
        if isinstance(cbt, dict) and cbt:
            column_by_table = {str(k): str(v) for k, v in cbt.items()}
        sid = override.get("source_user_id")
        if sid not in (None, ""):
            user_value = str(sid)

    if user_value is None and current_user is not None:
        user_value = _derive_from_snapshot(
            ds_id, getattr(current_user, "email", None), identity
        )

    return {
        "enabled": True,
        "column_by_table": column_by_table,
        "user_value": user_value,
    }


async def resolve_row_filter_for_user(
    db: Any, data_source: Any, conn: Any, *, as_user_email: str
) -> Dict[str, Any]:
    """Like ``resolve_row_filter``, but resolves the filter for an ARBITRARY
    target email instead of the signed-in request user (Rill P4 "view as").

    Used by the admin policy-probe endpoint to preview what ``as_user_email``
    would see, without impersonating them anywhere else. Skips the membership
    override lookup (that's keyed to the *signed-in* user's own principal id,
    not the probed target) and goes straight to email→snapshot derivation.
    Same fail-closed contract as ``resolve_row_filter``: a ``None`` user_value
    means "identity unknown" → ``apply_row_filter`` denies all rows. Never
    raises.
    """
    if not _flag_on():
        return {"enabled": False}
    if not as_user_email:
        return {"enabled": True, "column_by_table": {}, "user_value": None}

    ds_id = str(getattr(data_source, "id", "") or "")
    ctype = str(getattr(conn, "type", "") or "").lower()
    policy = _POLICY_BY_TYPE.get(ctype, _POLICY_BY_TYPE["openproject"])
    column_by_table = dict(policy["column_by_table"])
    identity = list(policy["identity"])

    user_value = _derive_from_snapshot(ds_id, as_user_email, identity)

    return {
        "enabled": True,
        "column_by_table": column_by_table,
        "user_value": user_value,
    }


# ── sync: rewrite the SQL (hot path, no DB) ─────────────────────────────────


def _deny(sql: str) -> str:
    """Wrap a query so it returns zero rows (fail-closed)."""
    body = (sql or "").rstrip(";").strip()
    return "SELECT * FROM (%s) AS _rls_guard WHERE 1=0" % body


def _inject(sql: str, column_by_table: Dict[str, str], value: str) -> str:
    """AST-rewrite: add ``<table>.<col> = <value>`` to every scope reading a
    guarded table. Raises on parse failure so the caller fails closed."""
    import sqlglot
    from sqlglot import expressions as exp

    tree = sqlglot.parse_one(sql, read="duckdb")
    lowered = {k.lower(): v for k, v in column_by_table.items()}
    injected = False
    for tbl in list(tree.find_all(exp.Table)):
        col = lowered.get((tbl.name or "").lower())
        if not col:
            continue
        select = tbl.find_ancestor(exp.Select)
        if select is None:
            continue
        alias = tbl.alias_or_name
        pred = exp.EQ(
            this=exp.column(col, table=alias),
            expression=exp.Literal.string(str(value)),
        )
        select.where(pred, copy=False)  # ANDs into any existing WHERE
        injected = True
    # Nothing guarded referenced (e.g. a pure dimension query) → leave as-is.
    return tree.sql(dialect="duckdb") if injected else sql


def apply_row_filter(client: Any, sql: Any) -> Any:
    """Rewrite ``sql`` to enforce the client's pre-resolved per-user row filter.

    Pass-through when the client isn't guarded or the guard is disabled. When
    guarded but identity is unknown or the SQL can't be safely rewritten, returns
    a zero-row query (fail-closed). Never raises.
    """
    if not isinstance(sql, str) or not sql.strip():
        return sql
    # Cheap gate first: only guarded client classes carry a spec.
    if type(client).__name__ not in _GUARDED_CLIENTS:
        return sql
    spec = getattr(client, "_bow_row_filter", None)
    if not isinstance(spec, dict) or not spec.get("enabled"):
        return sql

    value = spec.get("user_value")
    if value is None or value == "":
        logger.info("query_guard: no identity for guarded query → denying (fail-closed)")
        return _deny(sql)

    column_by_table = spec.get("column_by_table") or {}
    try:
        return _inject(sql, column_by_table, str(value))
    except Exception:
        logger.warning("query_guard: inject failed → denying (fail-closed)", exc_info=True)
        return _deny(sql)
