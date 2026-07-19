"""Async REST client for the vendored Open Terminal sandbox (HYBRID_TERMINAL_EXEC).

Open Terminal (github.com/open-webui/open-terminal, MIT, forked+trimmed into our
`cityagent-terminal` image) is a standalone FastAPI sandbox: a real shell + file
tools behind a Bearer-auth REST API, running in its own container on the internal
egress-locked `ca-network`. This module is the ONLY thing in the app that talks to
it — nothing here imports app models, so it stays a thin transport.

Design invariants:
- **Data only, never credentials.** Callers put data files (uploads, materialized
  query results as parquet) into the workspace; a DB connection string / OAuth
  token MUST NEVER be written into the terminal (that's the P5 fetch/analyze
  boundary — creds live in ca-app, the terminal only sees data).
- **Non-blocking exec.** `/execute` returns a process_id immediately; poll
  `/execute/{id}/status?wait=N` — mirrors the sandbox's own async model.
- **Per-user isolation.** Every workspace path is namespaced by user_id + report_id
  so one user/org can never read another's files.
- **Fail-soft.** Any transport error raises `TerminalUnavailable`; callers catch it
  and fall back to the in-process path. The app must never crash because the
  sandbox is down.

Config (env, set in docker-compose for the app service):
    OPEN_TERMINAL_URL       e.g. http://terminal:8000   (internal service name)
    OPEN_TERMINAL_API_KEY   Bearer key (Fernet-managed secret)
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import httpx

from app.settings.logging_config import get_logger

logger = get_logger(__name__)


class TerminalUnavailable(RuntimeError):
    """Raised when the terminal sandbox can't be reached — callers fall back."""


def _base_url() -> str:
    return (os.environ.get("OPEN_TERMINAL_URL") or "http://terminal:8000").rstrip("/")


def _api_key() -> str:
    return os.environ.get("OPEN_TERMINAL_API_KEY") or ""


def _headers() -> Dict[str, str]:
    key = _api_key()
    h = {"Content-Type": "application/json"}
    if key:
        h["Authorization"] = f"Bearer {key}"
    return h


class TerminalClient:
    """Thin async wrapper over the Open Terminal REST API.

    One instance per call site is fine (httpx.AsyncClient is created per request
    to stay simple / stateless; the sandbox is on the local docker network so
    connection setup is cheap). Timeouts are conservative — a long analysis runs
    non-blocking via execute()+poll_status(), not by holding one HTTP request open.
    """

    def __init__(self, *, base_url: Optional[str] = None, api_key: Optional[str] = None,
                 connect_timeout: float = 5.0):
        self._base = (base_url or _base_url()).rstrip("/")
        self._key = api_key if api_key is not None else _api_key()
        self._connect_timeout = connect_timeout

    def _hdrs(self) -> Dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self._key:
            h["Authorization"] = f"Bearer {self._key}"
        return h

    async def _request(self, method: str, path: str, *, timeout: float,
                       params: Optional[dict] = None, json: Optional[dict] = None) -> Any:
        url = f"{self._base}{path}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.request(method, url, headers=self._hdrs(),
                                            params=params, json=json)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout,
                httpx.TransportError) as e:
            raise TerminalUnavailable(f"terminal unreachable ({method} {path}): {e!r}") from e
        if resp.status_code >= 500:
            raise TerminalUnavailable(f"terminal {resp.status_code} ({method} {path}): {resp.text[:200]}")
        resp.raise_for_status()
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    # ------------------------------------------------------------------ health
    async def health(self) -> bool:
        """True if the sandbox answers. Never raises — for startup probes."""
        try:
            await self._request("GET", "/files/list", timeout=self._connect_timeout,
                                params={"path": "/"})
            return True
        except Exception as e:  # noqa: BLE001 - health must never propagate
            logger.debug("terminal health check failed: %r", e)
            return False

    # ------------------------------------------------------------------ exec
    async def execute(self, command: str, *, cwd: Optional[str] = None,
                      env: Optional[Dict[str, str]] = None, wait: Optional[float] = None) -> Dict[str, Any]:
        """Start a command. Returns {process_id, status, ...} (non-blocking).

        `wait` (seconds) lets the sandbox hold briefly for a fast command to
        finish before returning; None = return immediately with status 'running'.
        NEVER pass secrets in `env` — the terminal is credential-free by design.
        """
        body: Dict[str, Any] = {"command": command}
        if cwd:
            body["cwd"] = cwd
        if env:
            body["env"] = env
        params = {"wait": wait} if wait is not None else None
        # exec HTTP timeout must exceed the server-side `wait` so we don't drop the
        # connection before the sandbox replies.
        http_timeout = max(15.0, (wait or 0) + 10.0)
        return await self._request("POST", "/execute", timeout=http_timeout,
                                   params=params, json=body)

    async def poll_status(self, process_id: str, *, wait: Optional[float] = None,
                          offset: Optional[int] = None) -> Dict[str, Any]:
        """Get a process's status/output. `wait` blocks server-side up to N s for
        new output / completion; `offset` streams output incrementally."""
        params: Dict[str, Any] = {}
        if wait is not None:
            params["wait"] = wait
        if offset is not None:
            params["offset"] = offset
        http_timeout = max(15.0, (wait or 0) + 10.0)
        return await self._request("GET", f"/execute/{process_id}/status",
                                   timeout=http_timeout, params=params or None)

    async def run_to_completion(self, command: str, *, cwd: Optional[str] = None,
                                env: Optional[Dict[str, str]] = None,
                                overall_timeout: float = 120.0,
                                poll_wait: float = 5.0) -> Dict[str, Any]:
        """Convenience: start a command and poll until it exits or the overall
        timeout elapses. Returns the final status dict (has exit_code + output).
        Streams by polling with server-side `wait` so it's not a busy loop."""
        started = await self.execute(command, cwd=cwd, env=env)
        pid = started.get("process_id") or started.get("id")
        if not pid:
            return started  # already finished (server ran it inline)
        elapsed = 0.0
        last = started
        while elapsed < overall_timeout:
            last = await self.poll_status(pid, wait=poll_wait)
            status = (last.get("status") or "").lower()
            if status not in ("running", "pending", ""):
                return last
            if last.get("exit_code") is not None:
                return last
            elapsed += poll_wait
        # timed out — try to kill, return what we have
        try:
            await self.kill(pid)
        except Exception:  # noqa: BLE001
            pass
        last["timed_out"] = True
        return last

    async def kill(self, process_id: str) -> Any:
        return await self._request("DELETE", f"/execute/{process_id}", timeout=15.0)

    @staticmethod
    def output_text(result: Dict[str, Any], *, kind: Optional[str] = None) -> str:
        """Flatten a status dict's `output` (a list of {type,data} events) into a
        plain string. kind=None → all; 'output' → stdout only; 'error'/'stderr'
        → stderr only. Tolerates a bare string too."""
        out = result.get("output")
        if isinstance(out, str):
            return out
        if not isinstance(out, list):
            return ""
        want = None
        if kind == "output":
            want = {"output", "stdout"}
        elif kind in ("error", "stderr"):
            want = {"error", "stderr"}
        parts = []
        for ev in out:
            if not isinstance(ev, dict):
                continue
            if want is None or (ev.get("type") in want):
                parts.append(str(ev.get("data", "")))
        return "".join(parts)

    @staticmethod
    def succeeded(result: Dict[str, Any]) -> bool:
        return result.get("exit_code") == 0 and not result.get("timed_out")

    # ------------------------------------------------------------------ files
    async def write_file(self, path: str, content: str) -> Any:
        """Write a text file into the sandbox FS. For binary (parquet), the caller
        base64s into a small python -c writer, or uses a text/CSV interchange."""
        return await self._request("POST", "/files/write", timeout=30.0,
                                   json={"path": path, "content": content})

    async def read_file(self, path: str, *, start_line: Optional[int] = None,
                        end_line: Optional[int] = None) -> Any:
        params: Dict[str, Any] = {"path": path}
        if start_line is not None:
            params["start_line"] = start_line
        if end_line is not None:
            params["end_line"] = end_line
        return await self._request("GET", "/files/read", timeout=30.0, params=params)

    # -------------------------------------------------------------- workspace
    @staticmethod
    def workspace_for(user_id: str, report_id: str) -> str:
        """Per-user, per-report workspace path, RELATIVE to the sandbox user's
        home (which the sandbox resolves to `~` — an absolute `/home/<uid>` is
        root-owned and not writable). Logical separation by user_id + report_id;
        real OS isolation comes from OPEN_TERMINAL_MULTI_USER (per-user Linux
        home) + a per-identity API key in production. Caller ensures it exists
        via ensure_workspace()."""
        safe_u = "".join(c for c in str(user_id) if c.isalnum() or c in "-_")[:64] or "anon"
        safe_r = "".join(c for c in str(report_id) if c.isalnum() or c in "-_")[:64] or "scratch"
        return f"reports/{safe_u}/{safe_r}"

    async def ensure_workspace(self, user_id: str, report_id: str) -> str:
        """mkdir -p the per-user workspace (relative to home), return its path."""
        ws = self.workspace_for(user_id, report_id)
        await self.run_to_completion(f"mkdir -p {ws}", overall_timeout=15)
        return ws

    async def run_in_workspace(self, ws: str, command: str, *,
                               overall_timeout: float = 120.0) -> Dict[str, Any]:
        """Run a command with the workspace as cwd. Uses `cd <ws> && …` rather
        than the cwd param so a home-relative workspace resolves consistently."""
        return await self.run_to_completion(f"cd {ws} && {command}",
                                            overall_timeout=overall_timeout)

    async def cleanup_idle_workspaces(self, *, max_idle_minutes: int = 120) -> Any:
        """Delete per-user workspaces untouched for `max_idle_minutes` (data
        residency / hygiene). Workspaces are `reports/<uid>/<rid>` under the
        sandbox home; this removes stale ones so RAM-backed tmpfs doesn't fill and
        no result parquet lingers past its run. Fail-soft (returns the status).

        WHERE TO SCHEDULE: register as a periodic job alongside the other
        background sweeps in `main.py` (the leader block that starts
        `register_token_refresh_jobs` / connector auto-sync) — e.g. every 30 min,
        gated on `flags.TERMINAL_EXEC`, calling `asyncio.run`-free via the async
        scheduler. Left unscheduled here to avoid touching the boot path; the
        tmpfs mount already reclaims everything on container restart."""
        n = int(max_idle_minutes) if max_idle_minutes and max_idle_minutes > 0 else 120
        # -maxdepth 2 = the <uid>/<rid> workspace dirs; -mmin +N = idle beyond TTL.
        cmd = (
            "find reports -mindepth 2 -maxdepth 2 -type d -mmin +%d "
            "-exec rm -rf {} + 2>/dev/null; echo done" % n
        )
        return await self.run_to_completion(cmd, overall_timeout=30)

    async def write_ws_file(self, ws: str, name: str, content: str) -> Any:
        """Write a file into the workspace (workspace-relative name)."""
        return await self.write_file(f"{ws}/{name}", content)

    async def read_ws_file(self, ws: str, name: str) -> Any:
        return await self.read_file(f"{ws}/{name}")
