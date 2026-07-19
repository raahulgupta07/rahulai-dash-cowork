"""Julius-style persistent notebook kernel (HYBRID_NOTEBOOK_KERNEL).

Today every ``create_data`` call generates one self-contained
``def generate_df(ds_clients, excel_files)`` and runs it in a FRESH namespace
that dies at the end of the call — so the model must inline every step into one
big function (see ``coder.py``). A notebook kernel keeps ONE live namespace per
report across calls: variables built by an earlier cell (``df_total``,
``df_channel_type`` …) stay in memory, so each new cell can be a small snippet
that builds on them — exactly how Julius writes many tiny cells against a live
kernel.

Design invariants (do NOT relax):
- Reuses the SAME security fences as the one-shot path: ``validate_python_code``
  (AST deny-list + SyntaxError=fail-closed), the curated ``_fresh_safe_builtins``
  (no open/eval/exec/__import__/getattr at runtime), and the read-only SQL string
  guard inside ``QueryCapturingClientWrapper`` (via ``wrap_clients_for_capture``).
- Cells are top-level statements — NOT a ``generate_df`` function. The result of a
  cell is an explicit ``result = <df>`` if present, else the single new/changed
  non-empty DataFrame the cell produced (mirrors ``_recover_df_from_namespace``).
- Flag-gated at the call sites. This module is inert until a caller builds a
  kernel; importing it has no side effects.
- Bounded: ``KernelRegistry`` evicts on idle-TTL and caps live kernels, and every
  cell runs under the same process memory cap as the one-shot path.

The kernel is a PRIMITIVE. Wiring it into the create_data hot path is gated
behind ``HYBRID_NOTEBOOK_KERNEL`` at the call site; when the flag is OFF nothing
here is constructed and behaviour is byte-identical to the monolith path.
"""

from __future__ import annotations

import io
import time
import threading
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

# Reuse the one-shot path's security + capture machinery verbatim — never fork
# the fences (a divergent copy is how a sandbox escape slips in).
from app.ai.code_execution.code_execution import (
    validate_python_code,
    wrap_clients_for_capture,
    _fresh_safe_builtins,
    _maybe_apply_memory_cap,
    _STDOUT_REDIRECT_LOCK,
    ClientResolver,
)
from app.ai.code_execution.loadables import LoadablesResolver  # noqa: F401  (type hint / callers)


@dataclass
class CellResult:
    """Outcome of one kernel cell run."""
    df: Optional[pd.DataFrame]
    stdout: str
    queries: List[str]              # SQL executed by THIS cell only
    error: Optional[str] = None     # None on success; message on failure
    result_var: Optional[str] = None  # which namespace var was taken as the result
    duration_ms: float = 0.0


class NotebookKernel:
    """One persistent Python namespace for a single report/session.

    Seeded ONCE with the curated builtins + pandas/numpy + wrapped clients +
    loadable closures. Each ``run_cell`` execs a snippet INTO the same namespace
    so variables persist between cells. Never spawns threads/processes itself —
    the caller owns concurrency; a single kernel is not thread-safe and must be
    serialized (the registry hands out one kernel per report and callers hold it
    under the completion's own await-serialized flow).
    """

    def __init__(
        self,
        *,
        ds_clients: Dict[str, Any],
        excel_files: Optional[List[Any]] = None,
        organization_settings: Any = None,
        usage_context: Any = None,
        http_client: Any = None,
        load_step: Any = None,
        load_entity: Any = None,
        federate: Any = None,
        logger: Any = None,
    ) -> None:
        self.logger = logger
        self.created_at = time.monotonic()
        self.last_used = self.created_at
        self.cell_count = 0
        # A single kernel holds ONE shared namespace and is NOT safe to exec
        # concurrently. When PARALLEL_CELLS batches several create_data calls
        # against the same report, this lock serializes their run_cell()s so the
        # namespace can't be corrupted mid-cell. True parallel EXECUTION would
        # need isolated per-cell namespaces (which forfeits the shared-state
        # benefit) — deliberately out of scope; we keep shared state + serialize.
        self._cell_lock = threading.RLock()

        # Accumulating capture buffers (whole session). Per-cell queries are the
        # slice appended during that cell (tracked by index in run_cell).
        self._all_queries: List[str] = []
        self._all_timings: List[dict] = []

        raw = ds_clients if isinstance(ds_clients, ClientResolver) else ClientResolver(ds_clients or {})
        wrapped = wrap_clients_for_capture(
            raw,
            self._all_queries,
            self._all_timings,
            usage_context,
            organization_settings=organization_settings,
        )

        # The live namespace — the whole point. Same keys the one-shot path
        # injects (see code_execution.execute_code), so cell code that would
        # have worked inside generate_df works here unchanged.
        self.namespace: Dict[str, Any] = {
            '__builtins__': _fresh_safe_builtins(),
            '__name__': 'dash_notebook_kernel',
            'pd': pd,
            'db_clients': wrapped,
            'ds_clients': wrapped,      # alias — cells may use either name
            'excel_files': excel_files or [],
        }
        try:
            import numpy as _np
            self.namespace['np'] = _np
        except Exception:
            pass
        if load_step is not None:
            self.namespace['load_step'] = load_step
        if load_entity is not None:
            self.namespace['load_entity'] = load_entity
        if http_client is not None:
            self.namespace['http'] = http_client
        if federate is not None:
            self.namespace['federate'] = federate

    # ---- introspection for the coder prompt (what vars are already live) ----
    def live_vars(self, max_vars: int = 40) -> List[Dict[str, Any]]:
        """Manifest of user-built variables currently in the kernel.

        Feeds the cell prompt so the model knows what it can build on (names,
        dtypes, shape, head) instead of re-deriving from scratch. Skips builtins,
        injected helpers, and modules.
        """
        skip = {'pd', 'np', 'db_clients', 'ds_clients', 'excel_files',
                'load_step', 'load_entity', 'http', 'federate'}
        out: List[Dict[str, Any]] = []
        for k, v in self.namespace.items():
            if k.startswith('__') or k in skip:
                continue
            if isinstance(v, pd.DataFrame):
                out.append({
                    'name': k, 'kind': 'DataFrame',
                    'shape': [int(v.shape[0]), int(v.shape[1])],
                    'columns': [str(c) for c in list(v.columns)[:30]],
                })
            elif isinstance(v, pd.Series):
                out.append({'name': k, 'kind': 'Series', 'len': int(len(v))})
            elif isinstance(v, (int, float, str, bool)):
                out.append({'name': k, 'kind': type(v).__name__,
                            'value': str(v)[:80]})
            if len(out) >= max_vars:
                break
        return out

    def _pick_result(self, before_keys: set) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Decide which variable is this cell's result.

        Precedence: explicit ``result`` df → the single NEW non-empty df the
        cell created → the single changed/only non-empty df in the namespace.
        Mirrors ``_recover_df_from_namespace`` but prefers vars the cell just
        introduced so a long-lived kernel doesn't keep returning an old frame.
        """
        ns = self.namespace
        res = ns.get('result')
        if isinstance(res, pd.DataFrame):
            return res, 'result'

        def _frames(keys):
            return {
                k: ns[k] for k in keys
                if isinstance(ns.get(k), pd.DataFrame)
                and not k.startswith('__') and k not in ('pd', 'np')
                and len(ns[k].columns) > 0
            }

        new_frames = _frames(set(ns.keys()) - before_keys)
        if len(new_frames) == 1:
            k = next(iter(new_frames))
            return new_frames[k], k
        if new_frames:
            # Multiple new frames — prefer the last-inserted (dict preserves order).
            k = list(new_frames.keys())[-1]
            return new_frames[k], k

        all_frames = _frames(set(ns.keys()))
        if len(all_frames) == 1:
            k = next(iter(all_frames))
            return all_frames[k], k
        return None, None

    def run_cell(self, code: str) -> CellResult:
        """Validate + exec one cell snippet into the live namespace.

        Returns a CellResult. On failure the kernel state is preserved (prior
        cells' variables survive) so the caller can ask the model to fix ONLY
        this cell — the core reliability win over the monolith path.
        """
        started = time.monotonic()
        # Security: same AST fence as the one-shot path. SyntaxError = fail-closed.
        try:
            validate_python_code(code)
        except Exception as e:  # UnsafePythonError / SyntaxError
            return CellResult(df=None, stdout="", queries=[], error=str(e),
                              duration_ms=round((time.monotonic() - started) * 1000.0, 2))

        # Serialize concurrent cells against this kernel's shared namespace.
        with self._cell_lock:
            return self._run_cell_locked(code, started)

    def _run_cell_locked(self, code: str, started: float) -> CellResult:
        q_start = len(self._all_queries)
        before_keys = set(self.namespace.keys())
        stdout_text = ""
        err: Optional[str] = None

        _STDOUT_REDIRECT_LOCK.acquire()
        try:
            with io.StringIO() as cap:
                with redirect_stdout(cap):
                    _maybe_apply_memory_cap(self.logger)
                    try:
                        exec(code, self.namespace)  # noqa: S102 — curated builtins + AST-vetted
                    except Exception as e:
                        err = f"{type(e).__name__}: {e}"
                stdout_text = cap.getvalue()
        finally:
            _STDOUT_REDIRECT_LOCK.release()

        cell_queries = list(self._all_queries[q_start:])
        self.cell_count += 1
        self.last_used = time.monotonic()

        if err is not None:
            return CellResult(df=None, stdout=stdout_text, queries=cell_queries,
                              error=err,
                              duration_ms=round((self.last_used - started) * 1000.0, 2))

        df, var = self._pick_result(before_keys)
        return CellResult(df=df, stdout=stdout_text, queries=cell_queries,
                          error=None, result_var=var,
                          duration_ms=round((self.last_used - started) * 1000.0, 2))


class KernelRegistry:
    """Process-local registry of live kernels, keyed by report id.

    Bounded so a busy worker can't leak kernels: idle-TTL eviction + hard LRU
    cap. Not shared across ``--workers N`` (each worker keeps its own) — that's
    fine: a report's completion runs inside one worker, and a kernel is a
    within-completion accelerator, not durable state. On a cache miss (different
    worker) the caller simply builds a fresh kernel or falls back to the
    monolith path.
    """

    def __init__(self, *, max_kernels: int = 32, idle_ttl_s: float = 900.0) -> None:
        self._lock = threading.Lock()
        self._kernels: Dict[str, NotebookKernel] = {}
        self.max_kernels = max_kernels
        self.idle_ttl_s = idle_ttl_s

    def _sweep_locked(self) -> None:
        now = time.monotonic()
        # Idle eviction.
        stale = [k for k, ker in self._kernels.items()
                 if now - ker.last_used > self.idle_ttl_s]
        for k in stale:
            self._kernels.pop(k, None)
        # LRU cap.
        while len(self._kernels) > self.max_kernels:
            oldest = min(self._kernels.items(), key=lambda kv: kv[1].last_used)[0]
            self._kernels.pop(oldest, None)

    def get(self, report_id: str) -> Optional[NotebookKernel]:
        with self._lock:
            self._sweep_locked()
            return self._kernels.get(str(report_id))

    def put(self, report_id: str, kernel: NotebookKernel) -> None:
        with self._lock:
            self._kernels[str(report_id)] = kernel
            self._sweep_locked()

    def evict(self, report_id: str) -> None:
        with self._lock:
            self._kernels.pop(str(report_id), None)

    def get_or_create(self, report_id: str, factory) -> NotebookKernel:
        """Return the report's kernel, building one via ``factory()`` on miss."""
        with self._lock:
            self._sweep_locked()
            k = self._kernels.get(str(report_id))
            if k is not None:
                return k
        kernel = factory()  # build OUTSIDE the lock (may wrap clients / import)
        with self._lock:
            self._kernels[str(report_id)] = kernel
            self._sweep_locked()
        return kernel


# Process-local singleton. Import and use; construction is cheap and lazy.
_REGISTRY: Optional[KernelRegistry] = None


def get_registry() -> KernelRegistry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = KernelRegistry()
    return _REGISTRY
