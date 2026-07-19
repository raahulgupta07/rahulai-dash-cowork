"""Terminal-backed notebook kernel (HYBRID_TERMINAL_EXEC + HYBRID_NOTEBOOK_KERNEL).

P6: run the Julius-style CELL path in the Open Terminal sandbox instead of the
in-process `NotebookKernel`, for the upload-only lane (no live DB clients → the
sandbox stays credential-free). A drop-in for `NotebookKernel`:
`run_cell(code) -> CellResult` and `live_vars()` with the SAME shapes, so
create_data's existing 3-attempt self-heal loop works unchanged.

Persistence model: the sandbox has no long-lived Python REPL, but its FILESYSTEM
persists. Each cell is a self-contained program that (1) unpickles the namespace
from `_ns.pkl`, (2) re-injects pd/np + the uploaded-file shim, (3) execs the cell,
(4) recovers the result DataFrame (explicit `result`, else the last new/changed
non-empty df — mirrors `_recover_df_from_namespace`), (5) re-pickles the picklable
vars, (6) emits the df (base64 parquet), stdout, a var summary, or a traceback.
So variables built by an earlier cell are alive for the next one, exactly like the
in-process kernel — just across process boundaries via pickle.

`run_cell` is SYNC (create_data calls it via `asyncio.to_thread`); it drives the
async terminal client with `asyncio.run` inside that worker thread (no running
loop there). Never raises — a transport failure returns a CellResult with an error
so the caller falls back / retries.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import time
import uuid
from typing import Any, Dict, List, Optional

import pandas as pd

from app.ai.code_execution.kernel import CellResult
from app.ai.code_execution.terminal_client import TerminalClient, TerminalUnavailable
from app.settings.logging_config import get_logger

logger = get_logger(__name__)


def _proxy_setup_code(token: str, url: str, client_keys: List[str]) -> str:
    """TRUSTED harness snippet that installs the db_clients query-proxy shim.

    Each shim's execute_query(sql) POSTs {token, client_key, sql} to the app-side
    listener (reachable only on terminal-net) and returns the parquet rows the app
    ran through its fenced, read-only, row-filtered query path. Credentials never
    enter the sandbox — only this per-run capability token. Any non-ok response
    (unauthorized / over-limit / oversize / query error) raises so the cell fails
    cleanly and create_data falls back to the in-process path. urllib/json are
    stdlib; `pd` is imported at the top of the harness."""
    return (
        "import urllib.request as _urlreq\n"
        "import json as _pj, base64 as _pb, io as _pio\n"
        f"_PROXY_URL={url!r}\n"
        f"_PROXY_TOKEN={token!r}\n"
        "class _ProxyClient:\n"
        "    def __init__(self, key): self._key=key\n"
        "    def execute_query(self, sql, *a, **k):\n"
        "        _data=_pj.dumps({'token':_PROXY_TOKEN,'client_key':self._key,'sql':sql}).encode()\n"
        "        _req=_urlreq.Request(_PROXY_URL, data=_data, headers={'Content-Type':'application/json'}, method='POST')\n"
        "        try:\n"
        "            _r=_urlreq.urlopen(_req, timeout=125); _raw=_r.read()\n"
        "        except Exception as _e:\n"
        "            raise RuntimeError('query proxy unreachable: %r' % _e)\n"
        "        _obj=_pj.loads(_raw.decode())\n"
        "        if not _obj.get('ok'):\n"
        "            raise RuntimeError('query proxy rejected: %s' % str(_obj.get('error'))[:300])\n"
        "        return pd.read_parquet(_pio.BytesIO(_pb.b64decode(_obj['parquet_b64'])))\n"
        f"g['db_clients']={{_k:_ProxyClient(_k) for _k in {list(client_keys)!r}}}\n"
        "g['ds_clients']=g['db_clients']\n"
    )


def _harness(code_b64: str, files_repr: str, clients_setup: str = "") -> str:
    """The program run in the sandbox for one cell.

    `clients_setup` installs `g['db_clients']`/`g['ds_clients']`: empty for the
    upload-only lane, or the query-proxy shim when TERMINAL_QUERY_PROXY is on."""
    setup = clients_setup or ("g['ds_clients']={}\n" "g['db_clients']={}\n")
    return (
        "import base64, io, json, pickle, os, sys, traceback\n"
        "import pandas as pd\n"
        "try:\n"
        "    import numpy as np\n"
        "except Exception:\n"
        "    np = None\n"
        "_NS='_ns.pkl'\n"
        "g={}\n"
        "if os.path.exists(_NS):\n"
        "    try:\n"
        "        g=pickle.load(open(_NS,'rb'))\n"
        "    except Exception:\n"
        "        g={}\n"
        "g['pd']=pd\n"
        "if np is not None: g['np']=np\n"
        "class _F:\n"
        "    def __init__(s,path,description=''): s.path=path; s.description=description\n"
        f"g['excel_files']=[{files_repr}]\n"
        f"{setup}"
        f"_code=base64.b64decode('{code_b64}').decode()\n"
        "_out=io.StringIO(); _old=sys.stdout; _err=None\n"
        # P7 live streaming: tee each user print line to real stdout prefixed
        # `@@LIVE@@` so the app can forward it while the cell still runs. `_out`
        # keeps the clean buffered copy for the authoritative final capture.
        "class _Tee:\n"
        "    def __init__(s,buf,real): s.buf=buf; s.real=real\n"
        "    def write(s,t):\n"
        "        s.buf.write(t)\n"
        "        try:\n"
        "            for _ln in t.split(chr(10)):\n"
        "                if _ln.strip(): s.real.write('@@LIVE@@'+_ln+chr(10))\n"
        "            s.real.flush()\n"
        "        except Exception: pass\n"
        "        return len(t)\n"
        "    def flush(s):\n"
        "        try: s.real.flush()\n"
        "        except Exception: pass\n"
        "try:\n"
        "    sys.stdout=_Tee(_out,_old)\n"
        "    exec(_code, g)\n"
        "except Exception:\n"
        "    _err=traceback.format_exc()\n"
        "finally:\n"
        "    sys.stdout=_old\n"
        "def _isdf(x): return isinstance(x, pd.DataFrame)\n"
        "_res=None; _rv=None\n"
        "_reserved={'pd','np','excel_files','ds_clients','db_clients','__builtins__','_F'}\n"
        "if _err is None:\n"
        "    if _isdf(g.get('result')):\n"
        "        _res=g['result']; _rv='result'\n"
        "    else:\n"
        "        for k in reversed(list(g.keys())):\n"
        "            if k in _reserved or k.startswith('_'): continue\n"
        "            v=g.get(k)\n"
        "            if _isdf(v) and not v.empty:\n"
        "                _res=v; _rv=k; break\n"
        "_save={}\n"
        "for k,v in list(g.items()):\n"
        "    if k in _reserved: continue\n"
        "    try:\n"
        "        pickle.dumps(v); _save[k]=v\n"
        "    except Exception:\n"
        "        pass\n"
        "try:\n"
        "    pickle.dump(_save, open(_NS,'wb'))\n"
        "except Exception:\n"
        "    pass\n"
        "_vars=[]\n"
        "for k,v in _save.items():\n"
        "    sh=getattr(v,'shape',None)\n"
        "    _vars.append({'name':k,'type':type(v).__name__,'shape':list(sh) if sh is not None else None})\n"
        "print('@@STDOUT@@'+_out.getvalue()+'@@ENDSTDOUT@@')\n"
        "print('@@VARS@@'+json.dumps(_vars)+'@@ENDVARS@@')\n"
        "if _err:\n"
        "    print('@@ERR@@'+_err+'@@ENDERR@@')\n"
        "elif _res is not None:\n"
        "    b=io.BytesIO(); _res.to_parquet(b,index=False)\n"
        "    print('@@DF@@'+base64.b64encode(b.getvalue()).decode()+'@@ENDDF@@')\n"
        "    print('@@RV@@'+str(_rv)+'@@ENDRV@@')\n"
        "else:\n"
        "    print('@@NODF@@')\n"
    )


def _between(text: str, a: str, b: str) -> Optional[str]:
    if a in text and b in text:
        return text.split(a, 1)[1].split(b, 1)[0]
    return None


class TerminalKernel:
    """Drop-in for NotebookKernel that execs cells in the sandbox (upload-only)."""

    def __init__(self, *, excel_files: Optional[List[Any]] = None,
                 user_id: str = "anon", report_id: Optional[str] = None,
                 client: Optional[TerminalClient] = None, **_ignored: Any) -> None:
        self.excel_files = excel_files or []
        self.user_id = str(user_id or "anon")
        self.report_id = str(report_id or uuid.uuid4().hex[:12])
        self.client = client or TerminalClient()
        self.cell_count = 0
        self.last_used = time.monotonic()
        self._staged = False
        self._ws: Optional[str] = None
        self._shim_repr = ""
        self._live: List[Dict[str, Any]] = []
        # P5 query-proxy (HYBRID_TERMINAL_QUERY_PROXY): when set, cells get a
        # db_clients shim that POSTs to the app-side fenced query listener.
        # Refreshed per run (token is per-run) via set_proxy_run().
        self._proxy_token: Optional[str] = None
        self._proxy_url: Optional[str] = None
        self._proxy_keys: List[str] = []

    def set_proxy_run(self, *, token: Optional[str], url: Optional[str],
                      client_keys: Optional[List[str]] = None) -> None:
        """Install (or clear) the per-run query-proxy shim for subsequent cells.

        Called once at the start of each create_data run with a fresh capability
        token; passing token=None clears it (upload-only lane)."""
        self._proxy_token = token
        self._proxy_url = url
        self._proxy_keys = [str(k) for k in (client_keys or [])]

    # -- reachability (sync, for the create_data gate) --
    def reachable(self) -> bool:
        try:
            return asyncio.run(self.client.health())
        except Exception:  # noqa: BLE001
            return False

    async def _ensure_staged(self) -> str:
        if self._staged and self._ws:
            return self._ws
        ws = await self.client.ensure_workspace(self.user_id, self.report_id)
        reprs = []
        for idx, f in enumerate(self.excel_files):
            path = getattr(f, "path", None)
            if not path:
                continue
            import os
            if not os.path.exists(path):
                raise FileNotFoundError(f"excel file {idx}: {path!r}")
            ext = os.path.splitext(path)[1] or ".bin"
            local = f"data_{idx}{ext}"
            with open(path, "rb") as fh:
                b64 = base64.b64encode(fh.read()).decode()
            await self.client.write_ws_file(ws, f"{local}.b64", b64)
            dec = await self.client.run_in_workspace(
                ws, f"python3 -c \"import base64;open('{local}','wb')"
                    f".write(base64.b64decode(open('{local}.b64').read()))\"",
                overall_timeout=60)
            if not TerminalClient.succeeded(dec):
                raise RuntimeError(f"stage {local} failed: {TerminalClient.output_text(dec)[:200]}")
            desc = (getattr(f, "description", "") or "")
            reprs.append(f"_F({local!r}, {desc!r})")
        self._shim_repr = ", ".join(reprs)
        self._ws = ws
        self._staged = True
        return ws

    async def _arun_cell(self, code: str) -> CellResult:
        t0 = time.monotonic()
        ws = await self._ensure_staged()
        code_b64 = base64.b64encode((code or "").encode()).decode()
        clients_setup = ""
        if self._proxy_token and self._proxy_url:
            clients_setup = _proxy_setup_code(
                self._proxy_token, self._proxy_url, self._proxy_keys
            )
        await self.client.write_ws_file(
            ws, "cell.py", _harness(code_b64, self._shim_repr, clients_setup)
        )
        res = await self.client.run_in_workspace(ws, "python3 cell.py", overall_timeout=120)
        out = TerminalClient.output_text(res)
        return self._parse_output(out, t0, harness_ok=TerminalClient.succeeded(res))

    def _parse_output(self, out: str, t0: float, *, harness_ok: bool = True) -> CellResult:
        """Turn raw sandbox stdout into a CellResult. `@@LIVE@@`-prefixed lines
        (the P7 stream echo of user prints) are stripped first so they can never
        collide with the DF/ERR/VARS/STDOUT sentinels printed at the end."""
        dur = (time.monotonic() - t0) * 1000.0
        out = "\n".join(l for l in out.split("\n") if not l.startswith("@@LIVE@@"))

        if not harness_ok and "@@" not in out:
            # harness itself failed to run (not user-code error)
            return CellResult(df=None, stdout=out[:4000], queries=[],
                              error=out or "cell harness failed", duration_ms=dur)

        stdout = _between(out, "@@STDOUT@@", "@@ENDSTDOUT@@") or ""
        vars_json = _between(out, "@@VARS@@", "@@ENDVARS@@")
        if vars_json:
            try:
                self._live = json.loads(vars_json)
            except Exception:  # noqa: BLE001
                pass
        err = _between(out, "@@ERR@@", "@@ENDERR@@")
        if err:
            return CellResult(df=None, stdout=stdout, queries=[], error=err.strip(),
                              duration_ms=dur)
        df_b64 = _between(out, "@@DF@@", "@@ENDDF@@")
        if df_b64:
            df = pd.read_parquet(io.BytesIO(base64.b64decode(df_b64.strip())))
            rv = _between(out, "@@RV@@", "@@ENDRV@@")
            self.cell_count += 1
            return CellResult(df=df, stdout=stdout, queries=[],
                              error=None, result_var=(rv or None), duration_ms=dur)
        # ran clean but produced no DataFrame
        return CellResult(df=None, stdout=stdout, queries=[],
                          error=None, result_var=None, duration_ms=dur)

    async def arun_cell_stream(self, code: str):
        """P7 async-generator variant: yields ("live", text) for each new complete
        user-print line while the cell runs, then ("result", CellResult) once it
        exits. Fail-soft: any transport error → a single ("result", <error>)."""
        t0 = time.monotonic()
        self.last_used = time.monotonic()
        try:
            ws = await self._ensure_staged()
            code_b64 = base64.b64encode((code or "").encode()).decode()
            clients_setup = ""
            if self._proxy_token and self._proxy_url:
                clients_setup = _proxy_setup_code(
                    self._proxy_token, self._proxy_url, self._proxy_keys)
            await self.client.write_ws_file(
                ws, "cell.py", _harness(code_b64, self._shim_repr, clients_setup))
            started = await self.client.execute(f"cd {ws} && python3 cell.py")
            pid = started.get("process_id") or started.get("id")
            full = TerminalClient.output_text(started)
            forwarded = 0  # count of @@LIVE@@ lines already yielded
            if pid:
                elapsed, overall, poll_wait = 0.0, 120.0, 3.0
                while elapsed < overall:
                    last = await self.client.poll_status(pid, wait=poll_wait)
                    full = TerminalClient.output_text(last)
                    # Only forward COMPLETE lines (drop the trailing fragment).
                    live = [l[len("@@LIVE@@"):] for l in full.split("\n")[:-1]
                            if l.startswith("@@LIVE@@")]
                    if len(live) > forwarded:
                        chunk = "\n".join(live[forwarded:])
                        forwarded = len(live)
                        if chunk:
                            yield ("live", chunk)
                    status = (last.get("status") or "").lower()
                    if status not in ("running", "pending", "") or last.get("exit_code") is not None:
                        break
                    elapsed += poll_wait
                else:
                    try:
                        await self.client.kill(pid)
                    except Exception:  # noqa: BLE001
                        pass
            yield ("result", self._parse_output(full, t0))
        except TerminalUnavailable as e:
            yield ("result", CellResult(df=None, stdout="", queries=[],
                                        error=f"terminal unavailable: {e}", duration_ms=0.0))
        except Exception as e:  # noqa: BLE001 - never raise into the cell loop
            logger.warning("terminal kernel stream failed: %r", e)
            yield ("result", CellResult(df=None, stdout="", queries=[],
                                        error=f"terminal kernel error: {e}", duration_ms=0.0))

    # -- sync drop-in (create_data calls via asyncio.to_thread) --
    def run_cell(self, code: str) -> CellResult:
        self.last_used = time.monotonic()
        try:
            return asyncio.run(self._arun_cell(code))
        except TerminalUnavailable as e:
            return CellResult(df=None, stdout="", queries=[],
                              error=f"terminal unavailable: {e}", duration_ms=0.0)
        except Exception as e:  # noqa: BLE001 - never raise into the cell loop
            logger.warning("terminal kernel cell failed: %r", e)
            return CellResult(df=None, stdout="", queries=[],
                              error=f"terminal kernel error: {e}", duration_ms=0.0)

    def live_vars(self, max_vars: int = 40) -> List[Dict[str, Any]]:
        return list(self._live[:max_vars])
