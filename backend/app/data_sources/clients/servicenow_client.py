from app.data_sources.clients.base import DataSourceClient
from app.ai.prompt_formatters import Table, TableColumn, ForeignKey, ServiceFormatter
import requests
import pandas as pd
from contextlib import contextmanager
from typing import Optional, List


# Curated default table set when the admin does not override `tables`. These are
# the common ITSM tables; each is a real ServiceNow table name.
DEFAULT_TABLES = [
    "incident",
    "change_request",
    "problem",
    "sc_request",
    "cmdb_ci",
    "sys_user",
]

# ServiceNow internal_type → a coarse dtype label for the prompt formatters.
_TYPE_MAP = {
    "integer": "int",
    "decimal": "float",
    "float": "float",
    "currency": "float",
    "boolean": "bool",
    "glide_date": "date",
    "glide_date_time": "datetime",
    "due_date": "datetime",
    "reference": "reference",
    "glide_list": "str",
    "journal": "str",
    "journal_input": "str",
}


class ServiceNowClient(DataSourceClient):
    """ServiceNow ITSM live connector.

    Queries ServiceNow data through the REST Table API
    (`/api/now/table/<table>`) using HTTP Basic auth and encoded queries
    (`sysparm_query`). Schema is discovered from the metadata tables
    `sys_dictionary` (columns) and `sys_db_object` (table inheritance),
    resolving inherited fields up the `super_class` chain.

    Read-only: only GET requests are ever issued against table rows.
    """

    def __init__(
        self,
        instance_url: str,
        user: str,
        password: str,
        tables: Optional[str] = None,
        discover_all: bool = False,
        display_values: bool = True,
        verify_ssl: bool = True,
        **kwargs,
    ):
        self.instance_url = (instance_url or "").rstrip("/")
        self.user = user
        self.password = password
        self.tables = tables
        self.discover_all = bool(discover_all)
        self.display_values = bool(display_values)
        self.verify_ssl = bool(verify_ssl)
        self._session = None

    # ------------------------------------------------------------------ #
    # Connection helpers
    # ------------------------------------------------------------------ #

    @contextmanager
    def connect(self):
        """Yield a requests.Session with Basic auth + JSON headers."""
        try:
            session = requests.Session()
            session.auth = (self.user, self.password)
            session.headers.update({
                "Accept": "application/json",
                "Content-Type": "application/json",
            })
            self._session = session
            yield session
        except Exception as e:
            raise RuntimeError(f"Error connecting to ServiceNow: {e}")
        finally:
            if self._session is not None:
                self._session.close()
                self._session = None

    def _table_url(self, table: str) -> str:
        return f"{self.instance_url}/api/now/table/{table}"

    def _get(self, session, table: str, params: dict) -> list:
        """GET one page of a table (read-only). Returns the `result` list.

        Raises RuntimeError with a clear message on non-200 responses.
        """
        resp = session.get(
            self._table_url(table),
            params=params,
            verify=self.verify_ssl,
            timeout=60,
        )
        if resp.status_code == 401:
            raise RuntimeError(
                "ServiceNow authentication failed (401) — check the user / password."
            )
        if resp.status_code == 403:
            raise RuntimeError(
                f"ServiceNow denied access (403) to table '{table}' — the user lacks "
                f"read access to this table (grant the appropriate role)."
            )
        if resp.status_code != 200:
            detail = resp.text
            try:
                err = resp.json().get("error", {})
                detail = err.get("message") or err.get("detail") or detail
            except Exception:
                pass
            raise RuntimeError(
                f"ServiceNow request to '{table}' failed ({resp.status_code}): {detail}"
            )
        try:
            return resp.json().get("result", []) or []
        except Exception as e:
            raise RuntimeError(f"ServiceNow returned an unparseable response for '{table}': {e}")

    # ------------------------------------------------------------------ #
    # test_connection
    # ------------------------------------------------------------------ #

    def test_connection(self) -> dict:
        """Fetch a single-row page of sys_user to validate creds + reachability."""
        try:
            with self.connect() as session:
                self._get(session, "sys_user", {"sysparm_limit": 1})
            return {"success": True, "message": f"Connected to ServiceNow at {self.instance_url}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    # ------------------------------------------------------------------ #
    # Schema discovery
    # ------------------------------------------------------------------ #

    def _target_tables(self, session) -> List[str]:
        """Resolve the set of tables to expose."""
        if self.tables:
            names = [t.strip() for t in self.tables.split(",") if t.strip()]
        else:
            names = list(DEFAULT_TABLES)

        if self.discover_all:
            # Also list custom tables (u_% / x_%) from sys_db_object.
            try:
                for op, prefix in (("STARTSWITH", "u_"), ("STARTSWITH", "x_")):
                    rows = self._get(session, "sys_db_object", {
                        "sysparm_query": f"name{op}{prefix}",
                        "sysparm_fields": "name",
                        "sysparm_limit": 500,
                    })
                    for r in rows:
                        n = r.get("name")
                        if n and n not in names:
                            names.append(n)
            except Exception:
                # Discovery of custom tables is best-effort — never fail the whole
                # schema load over it.
                pass
        return names

    def _super_class_of(self, session, table: str) -> Optional[str]:
        """Return the parent table name (super_class) for a table, or None.

        `super_class` on sys_db_object is a reference; with display values it
        resolves to the parent table's name.
        """
        rows = self._get(session, "sys_db_object", {
            "sysparm_query": f"name={table}",
            "sysparm_fields": "name,super_class",
            "sysparm_display_value": "true",
            "sysparm_limit": 1,
        })
        if not rows:
            return None
        sup = rows[0].get("super_class")
        if isinstance(sup, dict):
            sup = sup.get("display_value") or sup.get("value")
        sup = (sup or "").strip()
        return sup or None

    def _dictionary_columns(self, session, table: str) -> list:
        """Fetch column definitions declared directly on `table` from sys_dictionary."""
        return self._get(session, "sys_dictionary", {
            "sysparm_query": f"name={table}^elementISNOTEMPTY",
            "sysparm_fields": "element,internal_type,reference",
            "sysparm_display_value": "false",
            "sysparm_limit": 2000,
        })

    def get_schema(self, table_name: str) -> Table:
        """Get the resolved schema (own + inherited columns) for one table."""
        with self.connect() as session:
            return self._build_table(session, table_name)

    def _build_table(self, session, table_name: str) -> Table:
        columns: List[TableColumn] = []
        fks: List[ForeignKey] = []
        seen: set = set()
        any_dict_rows = False

        # Walk the inheritance chain: incident ⊂ task ⊂ … collecting fields.
        current = table_name
        guard = 0
        while current and guard < 20:
            guard += 1
            rows = self._dictionary_columns(session, current)
            if rows:
                any_dict_rows = True
            for r in rows:
                element = r.get("element")
                if not element or element in seen:
                    continue
                seen.add(element)
                internal = (r.get("internal_type") or "").strip()
                # internal_type may come back as a dict when display values leak;
                # normalize to the raw value.
                if isinstance(r.get("internal_type"), dict):
                    internal = (r["internal_type"].get("value") or "").strip()
                dtype = _TYPE_MAP.get(internal, internal or "str")
                col = TableColumn(name=element, dtype=dtype)
                columns.append(col)

                if internal == "reference":
                    ref = r.get("reference")
                    if isinstance(ref, dict):
                        ref = ref.get("value") or ref.get("display_value")
                    ref = (ref or "").strip()
                    fks.append(ForeignKey(
                        column=TableColumn(name=element, dtype="reference"),
                        references_name=ref or "unknown",
                        references_column=TableColumn(name="sys_id", dtype="str"),
                    ))
            current = self._super_class_of(session, current)

        # sys_dictionary returning zero rows across the whole chain is how
        # ServiceNow surfaces a metadata-permission gap (HTTP 200 + empty result),
        # not a real "table has no columns". Fail loud with an actionable message.
        if not any_dict_rows:
            raise RuntimeError(
                f"No metadata returned for '{table_name}' — the ServiceNow user lacks "
                f"metadata (sys_dictionary) read access. Grant the "
                f"personalize_dictionary / rest_service role to the integration user."
            )

        pks = [TableColumn(name="sys_id", dtype="str")]
        return Table(name=table_name, columns=columns, pks=pks, fks=fks)

    def get_schemas(self) -> List[Table]:
        """Discover and return schemas for the target table set."""
        with self.connect() as session:
            table_names = self._target_tables(session)
            schemas: List[Table] = []
            empty_meta = 0
            errors: List[str] = []
            for name in table_names:
                try:
                    schemas.append(self._build_table(session, name))
                except RuntimeError as e:
                    msg = str(e)
                    if "lacks" in msg and "metadata" in msg:
                        empty_meta += 1
                    errors.append(f"{name}: {msg}")

            # If EVERY table came back with the metadata-permission signature,
            # this is a systemic read-access problem — surface it clearly rather
            # than returning an empty schema the user can't diagnose.
            if not schemas and empty_meta and empty_meta == len(table_names):
                raise RuntimeError(
                    "ServiceNow returned no column metadata for any table — the user "
                    "lacks metadata (sys_dictionary) read access. Grant the "
                    "personalize_dictionary / rest_service role to the integration user."
                )
            return schemas

    def prompt_schema(self) -> str:
        return ServiceFormatter(self.get_schemas()).table_str

    # ------------------------------------------------------------------ #
    # execute_query
    # ------------------------------------------------------------------ #

    def execute_query(
        self,
        table: str,
        sysparm_query: str = "",
        fields: Optional[str] = None,
        limit: Optional[int] = None,
        page_size: int = 1000,
        **kwargs,
    ) -> pd.DataFrame:
        """Run a read-only ServiceNow Table API query and return a DataFrame.

        Args:
            table: ServiceNow table name (e.g. "incident").
            sysparm_query: an encoded query, e.g.
                "active=true^priority=1^ORDERBYnumber".
            fields: optional comma-separated field list (sysparm_fields).
            limit: optional cap on total rows returned across all pages.
            page_size: rows per REST page (sysparm_limit per request).
        """
        if not table:
            raise ValueError("execute_query requires a `table` name")

        rows: List[dict] = []
        offset = 0
        with self.connect() as session:
            while True:
                remaining = None
                if limit is not None:
                    remaining = limit - len(rows)
                    if remaining <= 0:
                        break
                this_page = page_size if remaining is None else min(page_size, remaining)

                params = {
                    "sysparm_query": sysparm_query or "",
                    "sysparm_limit": this_page,
                    "sysparm_offset": offset,
                }
                if fields:
                    params["sysparm_fields"] = fields
                if self.display_values:
                    # "all" returns both raw value and display_value for every field.
                    params["sysparm_display_value"] = "all"

                page = self._get(session, table, params)
                if not page:
                    break
                rows.extend(page)
                if len(page) < this_page:
                    break
                offset += this_page

        return self._to_dataframe(rows)

    @staticmethod
    def _to_dataframe(rows: List[dict]) -> pd.DataFrame:
        """Flatten ServiceNow rows into a DataFrame.

        With sysparm_display_value=all each field is a {value, display_value}
        dict — flatten to the human-readable display_value (falling back to the
        raw value). Reference fields are dicts with a `link` too; still take
        display_value.
        """
        if not rows:
            return pd.DataFrame()

        flat = []
        for r in rows:
            out = {}
            for k, v in r.items():
                if isinstance(v, dict):
                    out[k] = v.get("display_value", v.get("value"))
                else:
                    out[k] = v
            flat.append(out)
        return pd.DataFrame(flat)

    # ------------------------------------------------------------------ #
    # description / system prompt
    # ------------------------------------------------------------------ #

    def system_prompt(self) -> str:
        return """
## ServiceNow ITSM Integration

Query ServiceNow data through the REST Table API using encoded queries.

Use `execute_query(table, sysparm_query, fields=None, limit=None)`:
- `table`: a ServiceNow table name, e.g. "incident", "change_request", "sys_user".
- `sysparm_query`: an ENCODED query string (ServiceNow syntax, NOT SQL):
  - AND = `^`, OR = `^OR`, order = `^ORDERBY<field>` / `^ORDERBYDESC<field>`.
  - operators: `field=value`, `field!=value`, `field>value`, `fieldLIKEvalue`,
    `fieldSTARTSWITHvalue`, `fieldISEMPTY`, `fieldISNOTEMPTY`.
  - dates: `sys_created_on>=javascript:gs.beginningOfLast7Days()`.

Examples:
```python
# Open P1 incidents, newest first
df = execute_query("incident", "active=true^priority=1^ORDERBYDESCsys_created_on")

# Change requests created in the last 30 days
df = execute_query("change_request",
                   "sys_created_on>=javascript:gs.daysAgoStart(30)")

# Only specific fields
df = execute_query("incident", "active=true",
                   fields="number,short_description,priority,state,assigned_to")
```

Notes:
- Read-only: this connector never creates/updates/deletes records.
- Reference fields (e.g. assigned_to, caller_id) resolve to human-readable names.
- `sys_id` is the primary key on every table.
"""

    @property
    def description(self) -> str:
        text = ("ServiceNow ITSM Client — query incidents, changes, problems, "
                "requests, CMDB and users via the REST Table API with encoded queries.")
        return text + "\n\n" + self.system_prompt()
