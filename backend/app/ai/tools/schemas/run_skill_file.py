from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


class RunSkillFileInput(BaseModel):
    """Input schema for the ``run_skill_file`` tool.

    Executes a bundled L3 *script* (kind='script') from a loaded skill by the
    skill's exact name plus a relative path under ``scripts/``. The script must
    define ``generate_df(ds_clients, excel_files, *args, **kwargs)`` and return a
    pandas DataFrame. It runs in the same AST-gated sandbox as widget code:
    forbidden imports (os/sys/subprocess/...) and SQL writes are rejected before
    execution. Data is reached through the ``ds_clients`` passed in — already
    scoped to the calling user's credentials — never via the filesystem.
    """

    skill: str = Field(
        ...,
        description="The exact skill name from the SKILLS catalog.",
    )
    path: str = Field(
        ...,
        description='Relative path of the script within the skill bundle, e.g. "scripts/cohort.py".',
    )
    args: Optional[str] = Field(
        default=None,
        description="Optional positional argument string forwarded to generate_df.",
    )
    sql: Optional[str] = Field(
        default=None,
        description=(
            "SQL to run; its rows are passed to the skill as input_df. Use for "
            "joins/aggregations. Prefer returning columns named `item` and `value`."
        ),
    )
    data_source: Optional[str] = Field(
        default=None,
        description="data source / client key to run sql against; default = first/only.",
    )
    title: Optional[str] = Field(
        default=None,
        description=(
            "Short, SPECIFIC title for the result this run produces, e.g. "
            "'Artist Revenue Pareto' or 'Customers by Country'. ALWAYS set a "
            "distinct title when you run the same skill more than once in a turn "
            "— it labels the chart/step so you (and the user) can tell the runs "
            "apart and reuse them in create_artifact. Without it every run is "
            "indistinguishable."
        ),
    )
    produces: str = Field(
        default="data",
        description=(
            "What the script outputs. 'data' (default): the script defines "
            "generate_df(ds_clients, excel_files, ...) returning a DataFrame and "
            "runs in the AST-gated sandbox (file I/O blocked). 'files': the script "
            "is a full document generator (e.g. python-pptx / openpyxl / "
            "python-docx) that WRITES its output file(s) into the current "
            "directory; it runs in the isolated terminal sandbox (file I/O "
            "allowed) and the produced files come back as downloadable links. Use "
            "'files' for PowerPoint / Excel / Word / PDF generation skills."
        ),
    )
    params: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "Structured content for a 'files' skill, passed to the script as the "
            "DECK_SPEC / SPEC JSON env var. Use this to hand real query results to "
            "a document generator — e.g. deck-pro reads {title, subtitle, kpis[], "
            "charts[], bullets} to build a slide deck. Put EXACT numbers from "
            "create_data here; never invent them. Ignored by 'data' skills."
        ),
    )
    code: Optional[str] = Field(
        default=None,
        description=(
            "GENERATIVE lane (produces='files' only): the FULL python document "
            "script YOU wrote — your own python-pptx/openpyxl/python-docx layout — "
            "to run directly instead of a bundled script. When set, this code runs "
            "in the sandbox and `path` is just a label (e.g. 'generated_deck.py'). "
            "The script MUST save exactly one output file into its working "
            "directory. Use this with the 'deck-studio' skill to design a custom "
            "deck; leave it null to run a skill's bundled script by `path`."
        ),
    )


class RunSkillFileOutput(BaseModel):
    success: bool
    skill: Optional[str] = None
    path: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[List[str]] = None
    preview: Optional[List[Any]] = None
    stdout: Optional[str] = None
    message: Optional[str] = None
    # Populated only by the 'files' lane: produced downloadable documents,
    # each {file_id, filename, content_type, size, download_url}.
    files: Optional[List[Any]] = None
