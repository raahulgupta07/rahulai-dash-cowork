from app.data_sources.clients.base import DataSourceClient
from app.ai.prompt_formatters import Table, TableColumn, ServiceFormatter
import requests
import pandas as pd
import json
from typing import List, Optional


# OpenSearch field-type -> generic dtype (best-effort; unknown types pass through as-is).
_OS_TYPE_MAP = {
    "text": "string",
    "keyword": "string",
    "long": "integer",
    "integer": "integer",
    "short": "integer",
    "byte": "integer",
    "double": "number",
    "float": "number",
    "half_float": "number",
    "scaled_float": "number",
    "boolean": "boolean",
    "date": "datetime",
    "date_nanos": "datetime",
    "ip": "string",
    "binary": "string",
    "object": "object",
    "nested": "object",
    "geo_point": "object",
    "geo_shape": "object",
}


class OpenSearchClient(DataSourceClient):
    """OpenSearch live client.

    Queries indices, aliases and data streams over the REST API. No
    opensearch-py dependency — plain `requests` against the cluster.

    Each index/alias/data-stream is exposed as one "table"; its columns are
    the flattened field mappings.

    Query two ways via `execute_query`:
    - Raw query DSL JSON body (dict) → POST `/<index>/_search`.
    - A SQL string → POST `/_plugins/_sql` (the OpenSearch SQL plugin).
    """

    def __init__(
        self,
        hosts: str,
        indices: Optional[str] = None,
        verify_ssl: bool = True,
        user: str = "",
        password: str = "",
    ):
        # `hosts` may be a comma-separated list; use the first reachable one.
        self.hosts = [h.strip().rstrip("/") for h in (hosts or "").split(",") if h.strip()]
        self.base_url = self.hosts[0] if self.hosts else ""
        # Optional index/alias/data-stream allow-list (patterns).
        self.indices = [i.strip() for i in (indices or "").split(",") if i.strip()]
        self.verify_ssl = bool(verify_ssl)
        self.user = user or ""
        self.password = password or ""

    # --- HTTP plumbing -----------------------------------------------------

    def _auth(self):
        # Basic auth ONLY when a user is set (open / AWS-signed clusters send none).
        return (self.user, self.password) if self.user else None

    def _request(self, method: str, path: str, json_body=None, timeout: int = 60):
        url = f"{self.base_url}/{path.lstrip('/')}"
        return requests.request(
            method,
            url,
            json=json_body,
            auth=self._auth(),
            verify=self.verify_ssl,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )

    # --- BaseClient contract ----------------------------------------------

    def test_connection(self) -> dict:
        """Ping cluster info at GET `/`."""
        if not self.base_url:
            return {"success": False, "message": "No OpenSearch host configured."}
        try:
            resp = self._request("GET", "/", timeout=30)
            if resp.status_code == 200:
                info = resp.json()
                name = (info.get("version") or {}).get("distribution") or info.get("cluster_name") or "OpenSearch"
                version = (info.get("version") or {}).get("number", "")
                return {"success": True, "message": f"Connected to {name} {version}".strip()}
            if resp.status_code in (401, 403):
                return {"success": False, "message": "Authentication failed. Check user / password."}
            return {"success": False, "message": f"OpenSearch error {resp.status_code}: {resp.text[:300]}"}
        except requests.exceptions.RequestException as e:
            return {"success": False, "message": f"Connection error: {e}"}

    def _list_index_names(self) -> List[str]:
        """Resolve the set of index/alias/data-stream names to expose."""
        names: List[str] = []

        # Concrete indices via _cat/indices.
        try:
            resp = self._request("GET", "/_cat/indices?format=json")
            if resp.status_code == 200:
                names.extend(row.get("index") for row in resp.json() if row.get("index"))
        except requests.exceptions.RequestException:
            pass

        # Aliases.
        try:
            resp = self._request("GET", "/_cat/aliases?format=json")
            if resp.status_code == 200:
                names.extend(row.get("alias") for row in resp.json() if row.get("alias"))
        except requests.exceptions.RequestException:
            pass

        # Data streams.
        try:
            resp = self._request("GET", "/_data_stream")
            if resp.status_code == 200:
                for ds in resp.json().get("data_streams", []) or []:
                    if ds.get("name"):
                        names.append(ds["name"])
        except requests.exceptions.RequestException:
            pass

        # De-dup, preserve order.
        seen = set()
        unique = []
        for n in names:
            if n and n not in seen:
                seen.add(n)
                unique.append(n)

        if self.indices:
            # Filter to configured patterns (supports trailing `*` wildcards).
            def _match(name: str) -> bool:
                for pat in self.indices:
                    if pat.endswith("*"):
                        if name.startswith(pat[:-1]):
                            return True
                    elif name == pat:
                        return True
                return False

            return [n for n in unique if _match(n)]

        # No override → drop system indices (names starting with `.`).
        return [n for n in unique if not n.startswith(".")]

    def _flatten_mapping(self, props: dict, prefix: str = "") -> List[TableColumn]:
        """Flatten OpenSearch `properties` mappings into dotted-name columns."""
        columns: List[TableColumn] = []
        for field, spec in (props or {}).items():
            if not isinstance(spec, dict):
                continue
            full = f"{prefix}.{field}" if prefix else field
            sub_props = spec.get("properties")
            if sub_props:
                # Object / nested — recurse into sub-fields.
                columns.extend(self._flatten_mapping(sub_props, full))
            else:
                os_type = spec.get("type", "object")
                columns.append(TableColumn(name=full, dtype=_OS_TYPE_MAP.get(os_type, os_type)))
        return columns

    def _table_for_index(self, index: str) -> Table:
        columns: List[TableColumn] = []
        try:
            resp = self._request("GET", f"/{index}/_mapping")
            if resp.status_code == 200:
                body = resp.json()
                # `_mapping` for an alias/data-stream may resolve to >1 backing index;
                # merge the mappings of whatever comes back.
                seen_cols = set()
                for _idx, idx_body in (body or {}).items():
                    props = (idx_body.get("mappings") or {}).get("properties") or {}
                    for col in self._flatten_mapping(props):
                        if col.name not in seen_cols:
                            seen_cols.add(col.name)
                            columns.append(col)
        except requests.exceptions.RequestException:
            pass
        return Table(name=index, columns=columns, pks=[], fks=[])

    def get_schemas(self) -> List[Table]:
        """One Table per index/alias/data-stream, columns = flattened field mappings."""
        return [self._table_for_index(name) for name in self._list_index_names()]

    def get_schema(self, table_name: str) -> Table:
        return self._table_for_index(table_name)

    def prompt_schema(self) -> str:
        return ServiceFormatter(self.get_schemas()).table_str

    # --- Query -------------------------------------------------------------

    def _parse_query(self, query):
        """Return a dict if `query` is (or parses to) a DSL body, else None (=SQL)."""
        if isinstance(query, dict):
            return query
        if isinstance(query, str):
            text = query.strip()
            if text.startswith("{"):
                try:
                    parsed = json.loads(text)
                    if isinstance(parsed, dict):
                        return parsed
                except (ValueError, json.JSONDecodeError):
                    return None
        return None

    def execute_query(self, query, index: Optional[str] = None, **kwargs) -> pd.DataFrame:
        """Run a DSL body or a SQL string.

        - dict / JSON-object string → query DSL → POST `/<index>/_search`.
          `index` defaults to `_all` when not given (or set it in the body via a
          top-level `"index"` key).
        - any other string → SQL → POST `/_plugins/_sql`.
        """
        dsl = self._parse_query(query)
        if dsl is not None:
            return self._run_dsl(dsl, index)
        return self._run_sql(query if isinstance(query, str) else str(query))

    def _run_dsl(self, body: dict, index: Optional[str]) -> pd.DataFrame:
        body = dict(body)
        # Allow the caller to name the index inside the body.
        idx = index or body.pop("index", None) or "_all"
        try:
            resp = self._request("POST", f"/{idx}/_search", json_body=body, timeout=120)
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Error executing OpenSearch query: {e}")
        if resp.status_code != 200:
            raise RuntimeError(f"OpenSearch _search failed ({resp.status_code}): {resp.text[:500]}")
        result = resp.json()

        # Aggregations take precedence when present (a request may have size:0).
        aggs = result.get("aggregations")
        if aggs:
            rows = self._flatten_aggregations(aggs)
            if rows:
                return pd.DataFrame(rows)

        hits = (result.get("hits") or {}).get("hits") or []
        records = []
        for h in hits:
            src = dict(h.get("_source") or {})
            src.setdefault("_id", h.get("_id"))
            src.setdefault("_index", h.get("_index"))
            records.append(src)
        return pd.DataFrame(records)

    def _run_sql(self, sql: str) -> pd.DataFrame:
        try:
            resp = self._request("POST", "/_plugins/_sql", json_body={"query": sql}, timeout=120)
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Error executing OpenSearch SQL: {e}")
        if resp.status_code != 200:
            raise RuntimeError(f"OpenSearch SQL failed ({resp.status_code}): {resp.text[:500]}")
        result = resp.json()
        columns = [c.get("name") or c.get("alias") for c in result.get("schema", [])]
        datarows = result.get("datarows", [])
        if columns:
            return pd.DataFrame(datarows, columns=columns)
        return pd.DataFrame(datarows)

    def _flatten_aggregations(self, aggs: dict) -> List[dict]:
        """Best-effort flatten of the `aggregations` block into rows.

        Handles the common shapes: bucket aggs (`buckets` list, optionally
        nested) and single metric aggs (`value`). Falls back to one row of
        top-level metric values.
        """
        rows: List[dict] = []

        def walk(node: dict, ctx: dict):
            handled = False
            for key, val in node.items():
                if not isinstance(val, dict):
                    continue
                buckets = val.get("buckets")
                if isinstance(buckets, list):
                    handled = True
                    for b in buckets:
                        new_ctx = dict(ctx)
                        new_ctx[key] = b.get("key_as_string", b.get("key"))
                        new_ctx[f"{key}_doc_count"] = b.get("doc_count")
                        # Recurse into any sub-aggregations on the bucket.
                        sub = {k: v for k, v in b.items()
                               if isinstance(v, dict) and ("buckets" in v or "value" in v)}
                        if sub:
                            walk(sub, new_ctx)
                        else:
                            rows.append(new_ctx)
                elif "value" in val:
                    ctx[key] = val.get("value")
            if not handled and ctx:
                rows.append(ctx)

        walk(aggs, {})
        return rows

    @property
    def description(self) -> str:
        loc = self.base_url or "OpenSearch"
        scope = ", ".join(self.indices) if self.indices else "all non-system indices"
        return f"""
OpenSearch cluster at {loc} (exposed indices: {scope}).

Each index / alias / data stream is a table; columns are the flattened field
mappings. Query with `execute_query`, TWO ways:

1) Query DSL (recommended) — pass a JSON object (or a dict). POST to _search.
   Name the index in the call arg `index=` or a top-level `"index"` key
   (defaults to _all). Aggregations are flattened into rows.

```python
# top authors (aggregation)
df = client.execute_query({{
    "index": "books",
    "size": 0,
    "aggs": {{"by_author": {{"terms": {{"field": "author.keyword", "size": 10}}}}}}
}})

# document search
df = client.execute_query({{"index": "books", "query": {{"match": {{"title": "opensearch"}}}}, "size": 100}})
```

2) SQL (OpenSearch SQL plugin) — pass a SQL string. POST to /_plugins/_sql.

```python
df = client.execute_query("SELECT author, COUNT(*) AS c FROM books GROUP BY author ORDER BY c DESC LIMIT 10")
```

Rules: read-only. Use `.keyword` sub-fields for exact term aggregations on text
fields. Only reference fields that exist in the schema.
"""
