"""Unit tests for PowerBIClient / MsFabricUserClient — the previously-untested
fragile core (429 handling, DMV-ladder abort, DAX truncation, error humanising,
measure-expression capture).

Pure logic; no live Power BI. HTTP + connect are stubbed.
"""
from __future__ import annotations

import types

import pandas as pd
import pytest

from app.data_sources.clients.powerbi_client import (
    PowerBIClient,
    PowerBIRateLimitError,
    PowerBIQueryError,
    _humanize_pbi_error,
)
from app.data_sources.clients.ms_fabric_user_client import _classify_fabric_user_error


@pytest.fixture(autouse=True)
def run_migrations():
    """Override the DB-migration autouse fixture from tests/conftest.py — these are
    pure-logic tests that never touch the database, so skip the (slow, SQLite-fragile)
    per-test migration cycle entirely."""
    yield


class _FakeResp:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = ""

    def json(self):
        return self._payload


def _client():
    c = PowerBIClient()
    c.connect = lambda: None          # no network
    c._build_headers = lambda: {}
    return c


# --------------------------------------------------------------------------- #
# _humanize_pbi_error — category mapping
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("status,text,expected_cat", [
    (401, "unauthorized", "auth"),
    (403, "does not have build permission", "no_access"),
    (429, "too many requests", "throttled"),
    (400, '{"error":{"message":"Cannot find table Foo"}}', "not_found"),
    (400, '{"error":{"message":"more than 1000000 rows"}}', "too_much_data"),
])
def test_humanize_pbi_error_categories(status, text, expected_cat):
    _tech, human, cat = _humanize_pbi_error(status, text)
    assert cat == expected_cat
    # human message must never leak the raw JSON envelope
    assert "{" not in human


# --------------------------------------------------------------------------- #
# P0-2 — column-stats aborts the ladder on throttle / auth (does NOT swallow to empty)
# --------------------------------------------------------------------------- #
def test_column_stats_reraises_rate_limit():
    c = _client()

    def boom(*a, **k):
        raise PowerBIRateLimitError("429", retry_after=5)

    c._execute_dax_internal = boom
    with pytest.raises(PowerBIRateLimitError):
        c._get_tables_via_column_stats("ws", "ds")


def test_column_stats_reraises_auth():
    c = _client()

    def boom(*a, **k):
        raise PowerBIQueryError("forbidden", "no build access", "no_access")

    c._execute_dax_internal = boom
    with pytest.raises(PowerBIQueryError):
        c._get_tables_via_column_stats("ws", "ds")


def test_column_stats_empty_db_is_not_an_error():
    """A genuinely empty database returns ([], True) — must NOT raise."""
    c = _client()

    def empty(*a, **k):
        raise RuntimeError("DAX Evaluate queries work only on databases which have at least one table")

    c._execute_dax_internal = empty
    tables, empty_db = c._get_tables_via_column_stats("ws", "ds")
    assert tables == [] and empty_db is True


# --------------------------------------------------------------------------- #
# P1 — DAX result truncation + marker
# --------------------------------------------------------------------------- #
def test_execute_dax_truncates_and_marks():
    c = _client()
    rows = [{"[T][v]": i} for i in range(50)]
    c._post_dax_with_retry = lambda url, body, headers: _FakeResp(
        200, {"results": [{"tables": [{"rows": rows}]}]}
    )
    df = c._execute_dax_internal("ws", "ds", "EVALUATE T", max_rows=10)
    assert len(df) == 10
    assert df.attrs["pbi_truncated"] is True
    assert df.attrs["pbi_total_rows"] == 50


def test_execute_dax_no_truncation_marks_false():
    c = _client()
    rows = [{"[T][v]": i} for i in range(5)]
    c._post_dax_with_retry = lambda url, body, headers: _FakeResp(
        200, {"results": [{"tables": [{"rows": rows}]}]}
    )
    df = c._execute_dax_internal("ws", "ds", "EVALUATE T", max_rows=100)
    assert len(df) == 5
    assert df.attrs["pbi_truncated"] is False


# --------------------------------------------------------------------------- #
# P1 — DAX cooldown short-circuits when robustness flag is on
# --------------------------------------------------------------------------- #
def test_dax_cooldown_short_circuits(monkeypatch):
    import time as _t
    import app.settings.hybrid_flags as hf

    fake_flags = types.SimpleNamespace(CONNECTOR_ROBUSTNESS=True)
    monkeypatch.setattr(hf, "flags", fake_flags)

    c = _client()
    c._dax_cooldown_until = _t.time() + 30  # active cooldown
    with pytest.raises(PowerBIRateLimitError):
        c._execute_dax_internal("ws", "ds", "EVALUATE T")


# --------------------------------------------------------------------------- #
# P2 — fetch_model_metadata captures the measure DAX Expression
# --------------------------------------------------------------------------- #
def test_fetch_model_metadata_captures_expression():
    c = _client()

    def fake_execute_query(dax, dataset_id=None, max_rows=None):
        if "MEASURES" in dax:
            return pd.DataFrame([{"[Name]": "Total Sales", "[Table]": "Sales",
                                  "[Expression]": "SUM(Sales[Amount])"}])
        return pd.DataFrame()  # relationships empty

    c.execute_query = fake_execute_query
    meta = c.fetch_model_metadata(["ds1"])
    assert meta["measures"][0]["expression"] == "SUM(Sales[Amount])"
    assert meta["measures"][0]["name"] == "Total Sales"


# --------------------------------------------------------------------------- #
# P1-c — Fabric user-login error classification
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("raw,needle", [
    ("AADSTS50076 strong auth required", "multi-factor"),
    ("AADSTS50126 invalid username or password", "check the email"),
    ("08001 error during handshakes before login", "network"),
    ("something weird", "user login"),
])
def test_classify_fabric_user_error(raw, needle):
    assert needle in _classify_fabric_user_error(Exception(raw)).lower()
