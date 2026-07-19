"""Run uploaded-file analysis inside the Open Terminal sandbox (HYBRID_TERMINAL_EXEC).

The P4 lane: a request that touches ONLY uploaded files (no live DB/warehouse
client) is credential-free, so its analysis code can run in the isolated sandbox
instead of the in-process ThreadPool. A crash/OOM there can't wound ca-app.

Strategy — reuse the coder's output verbatim. The coder already emits a
``def generate_df(ds_clients, excel_files)`` that reads ``excel_files[i].path``.
We:
  1. copy each uploaded file into the per-user workspace (binary-safe via base64),
  2. write the generated ``generate_df`` code + a tiny harness that calls it with a
     shim ``excel_files`` whose ``.path`` points at the copied-in files (ds_clients
     is ``{}`` — this lane has no live clients),
  3. run it; the harness serializes the returned DataFrame to parquet and emits it
     base64 on stdout between sentinels,
  4. read the parquet back → DataFrame (dtypes preserved).

Credential invariant: only data files + the (credential-free) generated code enter
the sandbox. No DB connection string / token is ever passed. Fail-soft: any error
raises so the caller falls back to the in-process executor.
"""

from __future__ import annotations

import base64
import io
import os
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from app.ai.code_execution.terminal_client import TerminalClient, TerminalUnavailable
from app.settings.logging_config import get_logger

logger = get_logger(__name__)

_BEGIN = "@@DF_PARQUET_B64_BEGIN@@"
_END = "@@DF_PARQUET_B64_END@@"

# Cap the result we ferry back over stdout (base64). Big results should not be
# streamed through the process log; guard and fail-soft to in-process if exceeded.
_MAX_RESULT_BYTES = 24 * 1024 * 1024  # 24 MB parquet


def _harness(generate_df_code: str, shim_paths: List[Tuple[str, str]]) -> str:
    """Build the python program run in the sandbox. `shim_paths` = list of
    (local_path, description). The user code defines generate_df; we call it."""
    files_repr = ", ".join(
        f"_F({p!r}, {d!r})" for p, d in shim_paths
    )
    return (
        "import base64, io\n"
        "class _F:\n"
        "    def __init__(self, path, description=''):\n"
        "        self.path = path\n"
        "        self.description = description\n"
        "\n"
        "# ---- coder-generated code (defines generate_df) ----\n"
        f"{generate_df_code}\n"
        "# ---- harness ----\n"
        f"excel_files = [{files_repr}]\n"
        "df = generate_df({}, excel_files)\n"
        "import pandas as pd\n"
        "if not isinstance(df, pd.DataFrame):\n"
        "    df = pd.DataFrame(df)\n"
        "buf = io.BytesIO()\n"
        "df.to_parquet(buf, index=False)\n"
        "raw = buf.getvalue()\n"
        f"print('ROWS', len(df))\n"
        f"print('{_BEGIN}' + base64.b64encode(raw).decode() + '{_END}')\n"
    )


async def run_uploaded_analysis(
    *,
    user_id: str,
    report_id: str,
    generate_df_code: str,
    files: List[Any],
    client: Optional[TerminalClient] = None,
    overall_timeout: float = 120.0,
) -> Dict[str, Any]:
    """Execute the coder's generate_df against uploaded `files` in the sandbox.

    `files` = the report file objects (each has `.path` on the ca-app FS; optional
    `.description`). Returns:
        {"df": DataFrame|None, "stdout": str, "error": str|None, "rows": int|None}
    Raises TerminalUnavailable (sandbox down) so the caller falls back in-process.
    """
    client = client or TerminalClient()
    ws = await client.ensure_workspace(user_id, report_id)

    # 1. copy each uploaded file into the workspace (binary-safe).
    shim: List[Tuple[str, str]] = []
    for idx, f in enumerate(files):
        path = getattr(f, "path", None)
        if not path or not os.path.exists(path):
            raise FileNotFoundError(f"uploaded file {idx} has no readable path: {path!r}")
        ext = os.path.splitext(path)[1] or ".bin"
        local_name = f"data_{idx}{ext}"
        with open(path, "rb") as fh:
            raw = fh.read()
        b64 = base64.b64encode(raw).decode()
        # write the base64 as a text file, decode it in-sandbox to the real bytes.
        await client.write_ws_file(ws, f"{local_name}.b64", b64)
        dec = await client.run_in_workspace(
            ws,
            f"python3 -c \"import base64;open('{local_name}','wb')"
            f".write(base64.b64decode(open('{local_name}.b64').read()))\"",
            overall_timeout=60,
        )
        if not TerminalClient.succeeded(dec):
            raise RuntimeError(f"failed to stage file {local_name}: "
                               f"{TerminalClient.output_text(dec)[:300]}")
        desc = getattr(f, "description", "") or ""
        shim.append((local_name, desc))

    # 2+3. write harness + run.
    await client.write_ws_file(ws, "run_analysis.py", _harness(generate_df_code, shim))
    result = await client.run_in_workspace(ws, "python3 run_analysis.py",
                                           overall_timeout=overall_timeout)
    stdout = TerminalClient.output_text(result)
    if not TerminalClient.succeeded(result):
        # surface the traceback for the caller's self-heal / fallback decision.
        return {"df": None, "stdout": stdout, "error": stdout or "non-zero exit",
                "rows": None}

    # 4. extract the parquet payload.
    if _BEGIN not in stdout or _END not in stdout:
        return {"df": None, "stdout": stdout, "error": "no result payload", "rows": None}
    b64 = stdout.split(_BEGIN, 1)[1].split(_END, 1)[0].strip()
    raw = base64.b64decode(b64)
    if len(raw) > _MAX_RESULT_BYTES:
        raise RuntimeError(f"terminal result too large ({len(raw)} bytes) — fall back")
    df = pd.read_parquet(io.BytesIO(raw))
    rows = None
    for line in stdout.splitlines():
        if line.startswith("ROWS "):
            try:
                rows = int(line.split()[1])
            except Exception:  # noqa: BLE001
                pass
    return {"df": df, "stdout": stdout, "error": None, "rows": rows if rows is not None else len(df)}
