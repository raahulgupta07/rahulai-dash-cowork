"""P1 Dashboard Spec — pure helpers to formalize an assembled visualization list into a
declarative widget SPEC (see /tmp/dashboard_spec_contract.md for the shared contract).

Additive, fail-soft: both functions are designed to never raise. Consumers should still
wrap calls defensively (see create_artifact.py hook), but these are safe by construction.
"""

from typing import Any, Dict, List, Optional

# Closed enum per the contract.
_VALID_WIDGET_TYPES = {"kpi", "bar", "line", "area", "donut", "scatter", "table"}


def _normalize(s: Any) -> str:
    """Lowercase + strip non-alphanumerics for tolerant matching."""
    try:
        return "".join(ch for ch in str(s or "").lower() if ch.isalnum())
    except Exception:
        return ""


def _match_governed_metric(widget: Dict[str, Any], governed_metrics: Dict[str, str]) -> Optional[str]:
    """Best-effort match of a widget against a governed-metrics map.

    `governed_metrics` keys are normalized measure/column names or metric names;
    values are the human metric name to tag. Matching is case/space-insensitive
    substring matching against the widget's title and column names. Never raises.
    """
    try:
        if not governed_metrics:
            return None
        candidates: List[str] = []
        title = widget.get("title")
        if title:
            candidates.append(str(title))
        for col in widget.get("columns") or []:
            if isinstance(col, str):
                candidates.append(col)
            elif isinstance(col, dict):
                for key in ("field", "colId", "headerName", "name"):
                    v = col.get(key)
                    if v:
                        candidates.append(str(v))

        norm_candidates = [_normalize(c) for c in candidates if c]
        norm_candidates = [c for c in norm_candidates if c]
        if not norm_candidates:
            return None

        # Exact match first, then substring match either direction.
        for key, metric_name in governed_metrics.items():
            norm_key = _normalize(key)
            if not norm_key:
                continue
            for cand in norm_candidates:
                if cand == norm_key or norm_key in cand or cand in norm_key:
                    return metric_name
        return None
    except Exception:
        return None


def _widget_type_from_ventry(ventry: Dict[str, Any]) -> str:
    """Map a viz entry's data_model_type/view type to the closed widget-type enum."""
    raw = ventry.get("data_model_type")
    if not raw:
        view = ventry.get("view") or {}
        if isinstance(view, dict):
            raw = (view.get("view") or {}).get("type") or view.get("type")
    t = str(raw or "").strip().lower()

    if t in ("single-value", "single_value", "metric", "kpi", "metric_card"):
        return "kpi"
    if t in ("bar", "column"):
        return "bar"
    if t == "line":
        return "line"
    if t == "area":
        return "area"
    if t in ("pie", "doughnut", "donut"):
        return "donut"
    if t == "scatter":
        return "scatter"
    return "table"


def build_dashboard_spec(
    visualizations: List[Dict[str, Any]],
    title: str,
    governed_metrics: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Build the declarative dashboard spec from an assembled visualization list.

    `governed_metrics`, when provided, is an optional dict of
    {normalized_name_or_measure: metric_name} used to tag widgets that map to
    an approved metric from the org's metrics catalog (sets widget["metric"]
    and widget["governed"]=True on a match). When None/empty, spec output is
    byte-identical to the pre-existing behavior.

    Never raises — any error yields the empty-widgets fallback shape.
    """
    try:
        widgets: List[Dict[str, Any]] = []
        for order, ventry in enumerate(visualizations or []):
            if not isinstance(ventry, dict):
                continue
            widget = {
                "id": str(ventry.get("id") or ""),
                "title": ventry.get("title") or "",
                "type": _widget_type_from_ventry(ventry),
                "columns": ventry.get("columns") or [],
                "order": order,
            }
            if governed_metrics:
                matched = _match_governed_metric(widget, governed_metrics)
                if matched:
                    widget["metric"] = matched
                    widget["governed"] = True
            widgets.append(widget)
        return {
            "version": 1,
            "kind": "dashboard",
            "title": title or "Untitled Artifact",
            "widgets": widgets,
        }
    except Exception:
        return {"version": 1, "kind": "dashboard", "title": title or "", "widgets": []}


# ---------------------------------------------------------------------------
# P3 Rich dashboard spec (flag HYBRID_DASHBOARD_PRO)
#
# Deterministic assembly of an ENRICHED spec (decision + insights + KPI/chart/
# table widgets with data EMBEDDED) from the visualization ventries the agent
# already produced. No LLM. Fail-soft by construction: any viz that can't be
# parsed is skipped; if nothing parses, returns None so the caller falls back.
# ---------------------------------------------------------------------------

import logging as _logging

_rich_logger = _logging.getLogger(__name__)

# Accent rotation shared by KPI tiles and chart series (contract v1).
# World-class muted categorical, led by the CityAgent warm accent (#C2541E) and
# ordered for maximum separation / colourblind legibility (terracotta · teal ·
# blue · ochre · violet · warm-slate). Kept in sync with the renderer's
# --ds-accent token in DashboardSpecGrid.vue. See skills_library/dashboard-pro.
_ACCENTS = ["#C2541E", "#2E7D5B", "#2F6DB0", "#B4772E", "#6C5CE0", "#8A8175"]

_MAX_X = 24          # max category/date points per chart
_MAX_SERIES = 4      # max measures/groups per chart

_SINGLE_VALUE_TYPES = {
    "single-value", "single_value", "metric", "metric_card", "metriccard",
    "kpi", "count", "big-number", "big_number", "bignumber",
}


def _to_number(v: Any) -> Optional[float]:
    """Coerce a cell to a JSON-safe number, else None. Never raises."""
    try:
        if isinstance(v, bool):
            return None
        if isinstance(v, (int, float)):
            return v
        s = str(v).strip().replace(",", "")
        if s == "" or s.lower() in ("nan", "none", "null"):
            return None
        f = float(s)
        return int(f) if f.is_integer() else f
    except Exception:
        return None


def _json_safe_value(v: Any) -> Any:
    """A single KPI cell as a JSON-safe number or string."""
    n = _to_number(v)
    if n is not None:
        return n
    if v is None:
        return 0
    try:
        return str(v)
    except Exception:
        return 0


def _inner_view(ventry: Dict[str, Any]) -> Dict[str, Any]:
    """Return the innermost view-config dict ({type,x,y,category,value,...})."""
    view = ventry.get("view") or {}
    if isinstance(view, dict):
        inner = view.get("view")
        if isinstance(inner, dict):
            return inner
        return view
    return {}


def _col_label_map(ventry: Dict[str, Any]) -> Dict[str, str]:
    """field -> headerName (display label) map from the ventry columns."""
    out: Dict[str, str] = {}
    for c in ventry.get("columns") or []:
        if isinstance(c, dict):
            field = c.get("field") or c.get("name") or c.get("headerName")
            if field:
                out[str(field)] = str(c.get("headerName") or c.get("field") or field)
        elif isinstance(c, str):
            out[c] = c
    return out


def _rich_widget_kind(ventry: Dict[str, Any], iv: Dict[str, Any]) -> str:
    """Map a viz to a rich widget bucket: kpi | line | bar | table."""
    raw = ventry.get("data_model_type") or iv.get("type") or ""
    t = str(raw).strip().lower()
    if t in _SINGLE_VALUE_TYPES:
        return "kpi"
    if t in ("line", "line_chart", "area", "area_chart"):
        return "line"
    if t in ("bar", "bar_chart", "column", "grouped", "pie", "pie_chart"):
        return "bar"
    return "table"


def _measure_list(y: Any) -> List[str]:
    """Normalize a view's y/value into a list of measure column names."""
    if y is None:
        return []
    if isinstance(y, str):
        return [y] if y.strip() else []
    if isinstance(y, (list, tuple)):
        return [str(m) for m in y if m]
    return [str(y)]


def _table_widget(ventry: Dict[str, Any], order: int) -> Optional[Dict[str, Any]]:
    """Fallback table widget — keeps the per-widget query fetch (query_id)."""
    query_id = ventry.get("query_id") or ventry.get("id")
    if not query_id:
        return None
    columns = []
    for c in ventry.get("columns") or []:
        if isinstance(c, dict):
            field = c.get("field") or c.get("name") or c.get("headerName")
            if field:
                columns.append({"field": str(field), "headerName": str(c.get("headerName") or field)})
        elif isinstance(c, str):
            columns.append({"field": c, "headerName": c})
    return {
        "id": str(ventry.get("id") or f"w{order}"),
        "order": order,
        "type": "table",
        "title": ventry.get("title") or "",
        "columns": columns,
        "query_id": str(query_id),
    }


def _kpi_widget(ventry: Dict[str, Any], iv: Dict[str, Any], order: int, accent_idx: int) -> Optional[Dict[str, Any]]:
    rows = ventry.get("rows") or []
    value_field = iv.get("value") or iv.get("metric")
    if not value_field:
        # Try the first numeric column as the single value.
        for c in ventry.get("columns") or []:
            field = c.get("field") if isinstance(c, dict) else c
            if field and rows and _to_number(rows[0].get(field)) is not None:
                value_field = field
                break
    if not value_field:
        return None

    agg = str(iv.get("aggregation") or "").strip().lower()
    value: Any = 0
    if rows:
        if len(rows) == 1 or agg not in ("sum", "avg", "average", "mean", "count", "min", "max"):
            value = _json_safe_value(rows[0].get(value_field))
        else:
            nums = [n for n in (_to_number(r.get(value_field)) for r in rows) if n is not None]
            if not nums:
                value = _json_safe_value(rows[0].get(value_field))
            elif agg == "sum":
                value = sum(nums)
            elif agg in ("avg", "average", "mean"):
                value = round(sum(nums) / len(nums), 4)
            elif agg == "count":
                value = len(nums)
            elif agg == "min":
                value = min(nums)
            elif agg == "max":
                value = max(nums)

    labels = _col_label_map(ventry)
    return {
        "id": str(ventry.get("id") or f"w{order}"),
        "order": order,
        "type": "kpi",
        "title": ventry.get("title") or labels.get(str(value_field), str(value_field)),
        "value": value,
        "unit": "",
        "sub": "",
        "delta": None,
        "accent": _ACCENTS[accent_idx % len(_ACCENTS)],
        "explain": None,
    }


def _chart_widget(ventry: Dict[str, Any], iv: Dict[str, Any], order: int, chart_type: str) -> Optional[Dict[str, Any]]:
    rows = ventry.get("rows") or []
    if not rows:
        return None
    labels = _col_label_map(ventry)
    vtype = str(ventry.get("data_model_type") or iv.get("type") or "").strip().lower()

    if vtype in ("pie", "pie_chart"):
        x_field = iv.get("category") or iv.get("x")
        measures = _measure_list(iv.get("value"))
    else:
        x_field = iv.get("x")
        measures = _measure_list(iv.get("y"))

    if not x_field or not measures:
        return None

    group_by = iv.get("groupBy") or iv.get("group_by")
    series: List[Dict[str, Any]] = []
    x: List[str] = []

    if group_by and len(measures) == 1:
        # Pivot a single measure by the group column -> one series per group.
        measure = measures[0]
        groups: List[str] = []
        lookup: Dict[tuple, Optional[float]] = {}
        for r in rows:
            xv = str(r.get(x_field))
            gv = str(r.get(group_by))
            if xv not in x:
                if len(x) >= _MAX_X:
                    continue
                x.append(xv)
            if gv not in groups and len(groups) < _MAX_SERIES:
                groups.append(gv)
            lookup[(xv, gv)] = _to_number(r.get(measure))
        for i, g in enumerate(groups):
            series.append({
                "name": g,
                "color": _ACCENTS[i % len(_ACCENTS)],
                "data": [(lookup.get((xl, g)) or 0.0) for xl in x],
            })
    else:
        x_rows = rows[:_MAX_X]
        x = [str(r.get(x_field)) for r in x_rows]
        for i, m in enumerate(measures[:_MAX_SERIES]):
            series.append({
                "name": labels.get(str(m), str(m)),
                "color": _ACCENTS[i % len(_ACCENTS)],
                "data": [(_to_number(r.get(m)) or 0.0) for r in x_rows],
            })

    if not x or not series:
        return None

    return {
        "id": str(ventry.get("id") or f"w{order}"),
        "order": order,
        "type": "chart",
        "title": ventry.get("title") or "",
        "chart_type": chart_type,
        "x": x,
        "series": series,
    }


def build_rich_dashboard_spec(
    visualizations: List[Dict[str, Any]],
    title: str,
    *,
    decision: Optional[Dict[str, Any]] = None,
    insights: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    """Deterministically assemble the ENRICHED dashboard spec (contract v1).

    Maps each visualization ventry to a KPI / chart / table widget by its
    viz/chart type, embedding chart data so the native renderer never fetches.
    Reads each viz's rows (``ventry["rows"]``) + encoding (``ventry["view"]``'s
    inner ``{type,x,y,category,value,groupBy}``). Fail-soft: a viz that can't be
    parsed is skipped; if NO widgets parse, returns None (caller falls back to
    the OFF-path spec / React blob). Never raises.
    """
    try:
        widgets: List[Dict[str, Any]] = []
        accent_idx = 0
        order = 0
        for ventry in visualizations or []:
            if not isinstance(ventry, dict):
                continue
            try:
                iv = _inner_view(ventry)
                kind = _rich_widget_kind(ventry, iv)
                widget: Optional[Dict[str, Any]] = None
                if kind == "kpi":
                    widget = _kpi_widget(ventry, iv, order, accent_idx)
                    if widget is not None:
                        accent_idx += 1
                elif kind in ("line", "bar"):
                    widget = _chart_widget(ventry, iv, order, kind)
                    if widget is None:
                        # Chart couldn't resolve x/y -> degrade to a table.
                        widget = _table_widget(ventry, order)
                else:
                    widget = _table_widget(ventry, order)

                if widget is not None:
                    widgets.append(widget)
                    order += 1
            except Exception:
                _rich_logger.debug("rich spec: skipped a visualization", exc_info=True)
                continue

        if not widgets:
            return None

        clean_insights = [str(s) for s in (insights or []) if s and str(s).strip()][:6]
        return {
            "kind": "dashboard",
            "title": title or "Untitled Artifact",
            "version": 1,
            "rich": True,
            "decision": decision if isinstance(decision, dict) else None,
            "insights": clean_insights,
            "widgets": widgets,
        }
    except Exception:
        _rich_logger.debug("rich spec: build_rich_dashboard_spec failed", exc_info=True)
        return None


# Map sense_making severity/confidence onto the decision contract enums.
_SEV_TO_LEVEL = {"critical": "ACT", "watch": "WATCH", "positive": "HOLD", "neutral": "HOLD"}
_CONF_TO_ENUM = {"high": "HIGH", "med": "MEDIUM", "medium": "MEDIUM", "low": "LOW"}


async def read_report_decision(db: Any, report: Any):
    """Read the report's most recent sense_making card → (decision, insights).

    Deterministic, no LLM. Reuses the persisted card that the chat enricher
    already attached to the answer completion (``sense_maker.get_stored_sense_making``).
    Fail-soft: any error / no card → (None, []).
    """
    try:
        report_id = getattr(report, "id", None)
        if report_id is None or db is None:
            return (None, [])
        from app.ai.knowledge.sense_maker import get_stored_sense_making
        sm = await get_stored_sense_making(db, str(report_id))
        if not isinstance(sm, dict):
            return (None, [])

        headline = sm.get("headline") or {}
        findings = sm.get("findings") or []

        decision: Optional[Dict[str, Any]] = None
        if isinstance(headline, dict) and headline.get("text"):
            sev = str(headline.get("severity") or "").strip().lower()
            conf = str(headline.get("confidence") or "").strip().lower()
            detail = ""
            if findings and isinstance(findings[0], dict):
                detail = str(
                    findings[0].get("so_what")
                    or findings[0].get("plain_language")
                    or findings[0].get("what")
                    or ""
                )
            decision = {
                "level": _SEV_TO_LEVEL.get(sev, "WATCH"),
                "confidence": _CONF_TO_ENUM.get(conf, "MEDIUM"),
                "headline": str(headline.get("text") or ""),
                "detail": detail,
            }

        insights: List[str] = []
        for f in findings:
            if isinstance(f, dict):
                txt = f.get("what") or f.get("plain_language") or f.get("so_what")
                if txt:
                    insights.append(str(txt))
        return (decision, insights[:6])
    except Exception:
        _rich_logger.debug("read_report_decision failed", exc_info=True)
        return (None, [])


def validate_spec(spec: Dict[str, Any]) -> bool:
    """Cheap shape/enum validation. Never raises."""
    try:
        if not isinstance(spec, dict):
            return False
        widgets = spec.get("widgets")
        if not isinstance(widgets, list):
            return False
        for w in widgets:
            if not isinstance(w, dict):
                return False
            if not w.get("id"):
                return False
            if w.get("type") not in _VALID_WIDGET_TYPES:
                return False
        return True
    except Exception:
        return False
