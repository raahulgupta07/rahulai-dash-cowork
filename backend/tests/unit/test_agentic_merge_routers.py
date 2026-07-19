"""Unit tests for the agentic-merge pure routers (P5/P6/P7/P8).

These are pure, deterministic, no-DB functions — the load-bearing decisions of
the one-box Work-task auto-pipeline. Lock their contracts: never raise, correct
picks, and the fail-soft / byte-identical-off guarantees.
"""
from app.ai.runner.source_picker import pick_sources
from app.ai.runner.scope_resolver import scope_tables
from app.ai.runner.runtime_router import classify_autonomy
from app.ai.runner.lane_router import classify_task_lane


# ---------------------------------------------------------------- source_picker
def _srcs():
    return [
        {"id": "1", "kind": "data_source", "name": "CRM Deals E2E", "table_count": 1},
        {"id": "2", "kind": "data_source", "name": "Music Store", "table_count": 11},
        {"id": "3", "kind": "file", "name": "notes.txt"},
    ]


def test_picker_name_match():
    assert pick_sources(prompt="analyze CRM deals", sources=_srcs()) == ["1"]


def test_picker_no_match_falls_back_to_ready():
    # nothing named -> every ready source (file + tabled data_source)
    got = set(pick_sources(prompt="write a poem", sources=_srcs()))
    assert got == {"1", "2", "3"}


def test_picker_respects_max_pick():
    assert len(pick_sources(prompt="write a poem", sources=_srcs(), max_pick=1)) == 1


def test_picker_empty_and_garbage_never_raise():
    assert pick_sources(prompt="x", sources=[]) == []
    assert pick_sources(prompt=None, sources=None) == []  # type: ignore
    assert pick_sources(prompt="a", sources=[{"no_id": 1}, "junk"]) == []  # type: ignore


# ---------------------------------------------------------------- scope_resolver
def _tables():
    return [{"name": n} for n in
            ("Employee", "Artist", "Album", "Customer", "Invoice", "Track", "Genre")]


def test_scope_proper_subset():
    assert set(scope_tables(prompt="album and artist sales", tables=_tables())) == {"Artist", "Album"}


def test_scope_all_or_none_returns_empty():
    # nothing matches -> [] (don't narrow)
    assert scope_tables(prompt="poem about clouds", tables=_tables()) == []
    # single-table source -> nothing to narrow
    assert scope_tables(prompt="artist", tables=[{"name": "Artist"}]) == []


def test_scope_respects_max_tables():
    tabs = [{"name": f"sales_{i}"} for i in range(20)] + [{"name": "other"}]
    got = scope_tables(prompt="sales", tables=tabs, max_tables=5)
    assert len(got) == 5


def test_scope_never_raises():
    assert scope_tables(prompt=None, tables=None) == []  # type: ignore
    assert scope_tables(prompt="x", tables=[{"bad": 1}, 7]) == []  # type: ignore


# ---------------------------------------------------------------- runtime_router
def test_autonomy_relaxes_readonly():
    assert classify_autonomy(prompt="Summarize CRM leads and build a dashboard") == "auto"
    assert classify_autonomy(prompt="Analyze the sales trend by region") == "auto"


def test_autonomy_keeps_manual_on_risk():
    for p in ("Delete stale rows and email the report",
              "Update the pricing table",
              "Deploy the new model",
              "send the invoice"):
        assert classify_autonomy(prompt=p) == "manual"


def test_autonomy_default_manual():
    assert classify_autonomy(prompt="") == "manual"
    assert classify_autonomy(prompt="hello there") == "manual"
    assert classify_autonomy(prompt=None) == "manual"  # type: ignore


def test_autonomy_never_returns_skip():
    for p in ("summarize", "analyze", "chart the data", "delete everything", ""):
        assert classify_autonomy(prompt=p) in ("manual", "auto")


# ------------------------------------------------------------------- lane_router
def test_lane_picks_openhands_for_code():
    assert classify_task_lane(prompt="write a python script to clean the data") == "openhands"
    assert classify_task_lane(prompt="scrape the site and dedupe") == "openhands"


def test_lane_native_for_analysis():
    assert classify_task_lane(prompt="what were total sales last month") == "native"
    assert classify_task_lane(prompt="") == "native"


def test_lane_never_raises():
    assert classify_task_lane(prompt=None) == "native"  # type: ignore
