"""Run Skill File Tool — execute a bundled L3 *script* from a loaded skill.

Native skill execution (Phase S3.2). Where ``read_skill_file`` only returns a
script's source for inspection, this tool actually runs it. The script is pulled
by skill name + relative path (same per-user/org visibility as ``load_skill`` via
``get_skill_body``), then executed through the existing ``StreamingCodeExecutor``
sandbox — the very engine that runs widget code. That means:

  * AST security gate: forbidden imports (os/sys/subprocess/socket/...) and SQL
    write statements are rejected BEFORE execution (UnsafePythonError/UnsafeSQLError).
  * Per-user data: the script's ``generate_df(ds_clients, excel_files, ...)`` receives
    the caller's already-credentialed, quota-wrapped data-source clients. Data is read
    via ``ds_clients[key].execute_query(sql)`` — never the filesystem.

The script contract: define ``generate_df(ds_clients, excel_files, *args, **kwargs)``
returning a pandas DataFrame. Gated by ``flags.SKILLS``.
"""

from typing import AsyncIterator, Dict, Any, Type, Optional
import asyncio
import logging
import os
import time as _time
from datetime import datetime

from pydantic import BaseModel

from app.ai.tools.base import Tool
from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.schemas.events import (
    ToolEvent,
    ToolStartEvent,
    ToolProgressEvent,
    ToolEndEvent,
    ToolErrorEvent,
)
from app.ai.tools.schemas.run_skill_file import (
    RunSkillFileInput,
    RunSkillFileOutput,
)

logger = logging.getLogger(__name__)

_PREVIEW_ROWS = 20
_DEFAULT_TIMEOUT_S = 60


def _timeout_s() -> int:
    raw = os.environ.get("SKILL_EXEC_TIMEOUT_S")
    if not raw:
        return _DEFAULT_TIMEOUT_S
    try:
        n = int(raw)
        return n if n > 0 else _DEFAULT_TIMEOUT_S
    except (TypeError, ValueError):
        return _DEFAULT_TIMEOUT_S


# Words dropped when deriving a filename from the user's chat ask — filler
# verbs/articles and format words that carry no topic ("write me a docx
# report on October revenue" -> "October-Revenue").
_NAME_STOPWORDS = frozenset(
    "a an the and or to for of in on with me please can you could would i we "
    "us my our your this that these those using use into as it about write "
    "create make generate produce build draft prepare give want need file "
    "document report docx pdf pptx deck slide slides presentation word excel "
    "xlsx analyze analyse analysis run do".split()
)


def _basename_from_chat(runtime_ctx: Dict[str, Any]) -> Optional[str]:
    """Derive a human filename slug from the user's chat prompt.

    Fallback only — SPEC filename/title win. Keeps topic words (stopwords
    dropped), TitleCase, max 7 words / 60 chars.
    """
    try:
        head = runtime_ctx.get("head_completion")
        raw = getattr(head, "prompt", None)
        if isinstance(raw, dict):
            raw = raw.get("content")
        if not isinstance(raw, str) or not raw.strip():
            return None
        import re as _re
        words = _re.findall(r"[A-Za-z0-9]+", raw)
        kept = [w for w in words if w.lower() not in _NAME_STOPWORDS][:7]
        if not kept:
            kept = words[:5]
        slug = "-".join(w if w.isupper() else w.capitalize() for w in kept)
        slug = slug[:60].strip("-")
        return slug or None
    except Exception:  # noqa: BLE001 — naming must never break the run
        return None


# --------------------------------------------------------------------------- #
# Per-turn call cap (anti-livelock)
# --------------------------------------------------------------------------- #
# The agent loop is already bounded by ``step_limit`` and run_guard caps
# CONCURRENT runs per user, but neither stops a single turn from re-invoking
# run_skill_file over and over (the "livelock" the SKILL_EXEC flag warns about).
# This adds a hard ceiling on run_skill_file calls per completion so enabling
# skill execution is safe. Fail-open when no completion id is available.
_DEFAULT_MAX_PER_COMPLETION = 8
_COMPLETION_TTL_S = 900
# {completion_id: (count, first_ts)} — module-level, opportunistically pruned.
_COMPLETION_CALLS: Dict[str, tuple] = {}


def _max_per_completion() -> int:
    raw = os.environ.get("SKILL_EXEC_MAX_PER_COMPLETION")
    if not raw:
        return _DEFAULT_MAX_PER_COMPLETION
    try:
        n = int(raw)
        return n if n > 0 else _DEFAULT_MAX_PER_COMPLETION
    except (TypeError, ValueError):
        return _DEFAULT_MAX_PER_COMPLETION


def _bump_completion(cid: Optional[str]) -> bool:
    """Count a run_skill_file call for ``cid``; return False once over the cap.

    Fail-open (returns True) when ``cid`` is falsy so a missing completion id can
    never block execution. Old entries TTL-expire to keep the dict bounded.
    """
    if not cid:
        return True
    now = _time.time()
    # Opportunistic cleanup (cheap; the dict only holds live-ish completions).
    for k, (_, ts) in list(_COMPLETION_CALLS.items()):
        if now - ts > _COMPLETION_TTL_S:
            _COMPLETION_CALLS.pop(k, None)
    cnt, first = _COMPLETION_CALLS.get(cid, (0, now))
    if now - first > _COMPLETION_TTL_S:
        cnt, first = 0, now
    cnt += 1
    _COMPLETION_CALLS[cid] = (cnt, first)
    return cnt <= _max_per_completion()


async def _new_skill_run(*, skill_id, user_id, org_id, path) -> Optional[str]:
    """Insert a SkillRun row (status='running') in an isolated session.

    Best-effort: never breaks the tool if tracking fails. Mirrors the isolated-
    session pattern used by record_skill_use (avoids the agent's shared session).
    """
    try:
        from app.settings.database import create_async_session_factory
        from app.models.skill_run import SkillRun

        maker = create_async_session_factory()
        async with maker() as db:
            run = SkillRun(
                skill_id=str(skill_id),
                owner_user_id=str(user_id) if user_id else None,
                organization_id=str(org_id) if org_id else None,
                path=path,
                status="running",
                started_at=datetime.utcnow(),
            )
            db.add(run)
            await db.commit()
            return str(run.id)
    except Exception as e:  # tracking must never break execution
        logger.warning(f"run_skill_file: could not create SkillRun: {e}")
        return None


async def _finish_skill_run(run_id, *, status, rows=None, stdout=None, error=None) -> None:
    if not run_id:
        return
    try:
        from app.settings.database import create_async_session_factory
        from app.models.skill_run import SkillRun
        from sqlalchemy import select

        maker = create_async_session_factory()
        async with maker() as db:
            res = await db.execute(select(SkillRun).where(SkillRun.id == str(run_id)))
            run = res.scalar_one_or_none()
            if run is None:
                return
            run.status = status
            run.rows = rows
            run.stdout = (stdout or None)
            run.error = (error or None)
            run.finished_at = datetime.utcnow()
            await db.commit()
    except Exception as e:
        logger.warning(f"run_skill_file: could not finalize SkillRun {run_id}: {e}")


class RunSkillFileTool(Tool):
    """Execute a bundled script from a loaded skill in the sandboxed code engine."""

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="run_skill_file",
            description=(
                "Execute a bundled script (kind='script', e.g. scripts/cohort.py) from a "
                "loaded skill. TWO modes via `produces`: (1) produces='data' (default) — the "
                "script defines generate_df(ds_clients, excel_files, ...) returning a "
                "DataFrame; runs in the AST-gated sandbox, reads data via ds_clients, never "
                "the filesystem; produces a chart/step you can compose with create_artifact. "
                "(2) produces='files' — a document generator (python-pptx / openpyxl / "
                "python-docx) that SAVES its output file(s) into its working directory; runs "
                "in the isolated terminal sandbox and returns downloadable links in "
                "output.files[]. Use 'files' for PowerPoint/Excel/Word/PDF skills. Use after "
                "load_skill when the SKILL.md tells you to run a script. For data mode ALWAYS "
                "pass a distinct `title` per run; for joins/aggregations pass `sql`."
            ),
            category="action",
            version="1.0.0",
            input_schema=RunSkillFileInput.model_json_schema(),
            output_schema=RunSkillFileOutput.model_json_schema(),
            max_retries=0,
            timeout_seconds=120,
            idempotent=False,
            is_active=True,
            required_permissions=[],
            tags=["skill", "file", "script", "execute"],
            observation_policy="on_trigger",
            allowed_modes=["chat", "deep"],
            examples=[
                {
                    "input": {"skill": "<skill-name>", "path": "scripts/cohort.py"},
                    "description": "Run a skill's bundled analysis script and get the result DataFrame",
                },
            ],
        )

    @property
    def input_model(self) -> Type[BaseModel]:
        return RunSkillFileInput

    @property
    def output_model(self) -> Type[BaseModel]:
        return RunSkillFileOutput

    async def run_stream(
        self, tool_input: Dict[str, Any], runtime_ctx: Dict[str, Any]
    ) -> AsyncIterator[ToolEvent]:
        try:
            data = RunSkillFileInput(**tool_input)
        except Exception as e:
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Invalid input: {e}", "code": "INVALID_INPUT"},
            )
            return

        yield ToolStartEvent(
            type="tool.start", payload={"skill": data.skill, "path": data.path}
        )

        context_hub = runtime_ctx.get("context_hub")
        db = context_hub.db if context_hub else runtime_ctx.get("db")
        organization = (
            context_hub.organization if context_hub else runtime_ctx.get("organization")
        )
        user = runtime_ctx.get("user")
        settings = runtime_ctx.get("settings")
        ds_clients = runtime_ctx.get("ds_clients") or {}

        if not all([db, organization]):
            yield ToolErrorEvent(
                type="tool.error",
                payload={
                    "error": "Missing required runtime context (db, organization)",
                    "code": "MISSING_CONTEXT",
                },
            )
            return

        run_id = None
        try:
            from app.ai.skills.loader import get_skill_body
            from app.ai.skills.files import get_skill_file, KIND_SCRIPT
            from app.ai.code_execution.code_execution import (
                StreamingCodeExecutor,
                UnsafePythonError,
                UnsafeSQLError,
            )

            user_id = str(user.id) if user else None

            # Per-user/org visibility — identical gate to load_skill/read_skill_file.
            body = await get_skill_body(
                db,
                organization_id=str(organization.id),
                user_id=user_id,
                name=data.skill,
            )
            if not body:
                yield _fail(data.skill, data.path, "Skill not found or not available.")
                return

            # GENERATIVE lane (deck-studio): the agent wrote its OWN document script
            # and passed it as `code`. Skip the bundled-file load entirely and run
            # that code in the files sandbox. Flag-gated + files-only; the sandbox
            # (egress-locked, credential-free, tmpfs) is the containment boundary.
            _gen_code = (getattr(data, "code", None) or "").strip()
            _produces = (getattr(data, "produces", "data") or "data").strip().lower()
            if _gen_code:
                try:
                    from app.settings.hybrid_flags import flags as _f
                    _gen_ok = bool(getattr(_f, "DECK_STUDIO", False))
                except Exception:
                    _gen_ok = False
                if not _gen_ok:
                    yield _fail(body["name"], data.path,
                                "Generative document code is not enabled here. "
                                "Run a bundled skill script by path, or use deck-pro.")
                    return
                if _produces != "files":
                    yield _fail(body["name"], data.path,
                                "Generative `code` requires produces='files'.")
                    return
                code = _gen_code
                # Synthetic file record — `path` is just a label downstream.
                file = {"path": (data.path or "generated_deck.py"), "kind": KIND_SCRIPT}
            else:
                file = await get_skill_file(db, skill_id=body["id"], path=data.path)
                if not file:
                    yield _fail(body["name"], data.path, "File not found in skill bundle.")
                    return

                if file.get("kind") != KIND_SCRIPT:
                    yield _fail(
                        body["name"],
                        data.path,
                        f"'{data.path}' is kind='{file.get('kind')}', not a runnable script. "
                        "Use read_skill_file to read non-script resources.",
                    )
                    return

                code = file.get("content") or ""
                if not code.strip():
                    yield _fail(body["name"], data.path, "Script is empty.")
                    return

            # Per-turn call cap (anti-livelock): a single completion may only run
            # a bounded number of skill scripts. Checked after validation so a bad
            # path/kind never consumes the budget. Fail-open without a completion id.
            _comp = (
                runtime_ctx.get("system_completion")
                or runtime_ctx.get("head_completion")
            )
            _cid = (
                str(getattr(_comp, "id", "") or "")
                or (runtime_ctx.get("agent_execution_id") or "")
            )
            if not _bump_completion(_cid):
                yield _fail(
                    body["name"], data.path,
                    f"Skill-script execution cap reached for this turn "
                    f"({_max_per_completion()} runs). Compose the results you already "
                    f"have with create_artifact instead of running more scripts.",
                )
                return

            from app.ai.skills.run_guard import user_run_slot, SkillRunBusyError

            # ------------------------------------------------------------------ #
            # FILE lane: document-producing scripts run in the terminal sandbox
            # (file I/O allowed) and return downloadable files. Data lane below is
            # unchanged. Same run_guard concurrency cap applies.
            # ------------------------------------------------------------------ #
            if (getattr(data, "produces", "data") or "data").strip().lower() == "files":
                from app.ai.code_execution.terminal_skill_exec import run_file_skill

                try:
                    slot = user_run_slot(user_id)
                    await slot.__aenter__()
                except SkillRunBusyError as e:
                    yield _fail(body["name"], data.path, str(e))
                    return

                run_id = await _new_skill_run(
                    skill_id=body["id"], user_id=user_id,
                    org_id=str(organization.id), path=file.get("path", data.path),
                )
                report = runtime_ctx.get("report")
                report_id = str(getattr(report, "id", "") or "") or None
                # Non-secret per-run config injected into the sandbox as env.
                # Sources: the skill name/title + any frontmatter `config` defaults
                # (skill_metadata.config). Per-user overrides are a future UI layer;
                # NEVER put credentials here (the sandbox is credential-free).
                skill_env = {"SKILL_NAME": body.get("name") or data.skill}
                if getattr(data, "title", None) and data.title.strip():
                    skill_env["SKILL_TITLE"] = data.title.strip()
                try:
                    _meta = body.get("skill_metadata") or {}
                    _cfg = _meta.get("config") if isinstance(_meta, dict) else None
                    if isinstance(_cfg, dict):
                        for _k, _v in _cfg.items():
                            if isinstance(_v, (str, int, float, bool)):
                                skill_env[str(_k)] = str(_v)
                except Exception:
                    pass
                # Structured content seam: the agent's `params` (real query results
                # etc.) reach the document script as a JSON env var. Exposed under
                # both DECK_SPEC (deck-pro) and the generic SPEC so any files skill
                # can read it. Capped to keep the shell env sane. Phase 4: when the
                # deck spec carries no theme, inject the org's brand deck theme.
                _output_basename: Optional[str] = None
                try:
                    _params = getattr(data, "params", None)
                    if isinstance(_params, dict) and _params:
                        import json as _json
                        _p = dict(_params)
                        if not _p.get("theme"):
                            _theme = await _org_deck_theme(db, str(organization.id))
                            if _theme:
                                _p["theme"] = _theme
                        _spec_json = _json.dumps(_p, ensure_ascii=False)
                        if len(_spec_json) <= 60000:
                            skill_env["DECK_SPEC"] = _spec_json
                            skill_env["SPEC"] = _spec_json
                        else:
                            logger.warning(
                                "run_skill_file: params too large (%d) — skipped",
                                len(_spec_json),
                            )
                        # Human filename: explicit SPEC filename > SPEC title,
                        # slugified so the user downloads
                        # "MM-Conso-Q2-CRM-Summary.pptx" not "deck.pptx".
                        try:
                            _title = _p.get("filename") or _p.get("title")
                            if isinstance(_title, str) and _title.strip():
                                import re as _re
                                _t = os.path.splitext(_title)[0]
                                _slug = _re.sub(r"[^A-Za-z0-9]+", "-", _t).strip("-")
                                if _slug:
                                    _output_basename = _slug[:60].strip("-")
                        except Exception:
                            _output_basename = None
                except Exception as _pe:
                    logger.warning("run_skill_file: params serialize failed: %s", _pe)
                # No usable SPEC name -> derive one from the user's chat ask so
                # outputs never fall back to script-hardcoded deck.pptx/report.docx.
                if not _output_basename:
                    _output_basename = _basename_from_chat(runtime_ctx)
                try:
                    from app.settings.hybrid_flags import flags as _flags
                    _do_qa = bool(getattr(_flags, "DECK_VISUAL_QA", False))
                except Exception:
                    _do_qa = False
                try:
                    files, f_stdout, f_err, f_qa = await run_file_skill(
                        code=code,
                        user_id=user_id,
                        org_id=str(organization.id),
                        report_id=report_id,
                        completion_id=(_cid or None),
                        env=skill_env,
                        visual_qa=_do_qa,
                        output_basename=_output_basename,
                    )
                finally:
                    await slot.__aexit__(None, None, None)

                if f_err or not files:
                    friendly = {
                        "sandbox_unavailable": "The document sandbox is unavailable — cannot run file-producing skills right now.",
                        "no_output_files": "The script ran but wrote no output file. A 'files' skill MUST save a document into its working directory, e.g. Presentation.save('deck.pptx').",
                    }.get(f_err, f"The document skill did not produce a downloadable file ({f_err or 'unknown error'}).")
                    await _finish_skill_run(
                        run_id, status="error",
                        error=(f_err or "no_files"),
                        stdout=(f_stdout or None),
                    )
                    yield _fail(body["name"], data.path, friendly)
                    return

                await _finish_skill_run(
                    run_id, status="success", rows=len(files),
                    stdout=(f_stdout or "").strip() or None,
                )
                fnames = ", ".join(str(f.get("filename")) for f in files)
                f_summary = (
                    f"Ran document skill '{file.get('path', data.path)}' from "
                    f"'{body['name']}' in the sandbox → produced {len(files)} "
                    f"file(s): {fnames}. Each is downloadable via output.files[].download_url."
                )
                # Phase 2 — surface any layout-QA defects so the agent can rebuild
                # with corrected params instead of shipping a broken-looking deck.
                if f_qa:
                    _lines = "; ".join(
                        f"slide {q.get('slide')}: {q.get('type')} — {q.get('detail')}"
                        for q in f_qa[:8]
                    )
                    f_summary += (
                        f" ⚠ Visual QA flagged {len(f_qa)} layout issue(s): {_lines}. "
                        f"Consider shortening long text or reducing items, then rebuild."
                    )
                f_out = RunSkillFileOutput(
                    success=True, skill=body["name"], path=file.get("path", data.path),
                    stdout=(f_stdout or "").strip() or None, files=files,
                )
                yield ToolEndEvent(
                    type="tool.end",
                    payload={
                        "output": f_out.model_dump(),
                        "observation": {
                            "summary": f_summary,
                            "skill": body["name"],
                            "path": file.get("path", data.path),
                            "files": files,
                            "stdout": (f_stdout or "").strip(),
                            "qa_issues": f_qa or [],
                        },
                    },
                )
                return

            # Per-user concurrency cap (fast reject if user is at their limit).
            try:
                slot = user_run_slot(user_id)
                await slot.__aenter__()
            except SkillRunBusyError as e:
                yield _fail(body["name"], data.path, str(e))
                return

            # Track this run (isolated session; best-effort).
            run_id = await _new_skill_run(
                skill_id=body["id"], user_id=user_id,
                org_id=str(organization.id), path=file.get("path", data.path),
            )

            # Optionally run a SQL query whose rows are passed to the skill as
            # input_df. Fail-soft: a bad query logs + continues WITHOUT input_df
            # (the skill still runs, just without the pre-computed frame).
            input_df = None
            if data.sql and data.sql.strip():
                input_df = await _run_input_query(
                    ds_clients, data.data_source, data.sql,
                )

            # Execute in the existing sandbox. The AST gate + SQL guard run inside
            # execute_code_async before exec(); clients are the caller's own.
            # enforce_limits=True activates the optional RLIMIT_AS mem cap when
            # SKILL_EXEC_MEM_CAP_MB is set. Hard wall-clock timeout via wait_for.
            executor = StreamingCodeExecutor(organization_settings=settings)
            try:
                df, stdout, queries = await asyncio.wait_for(
                    executor.execute_code_async(
                        code=code,
                        ds_clients=ds_clients,
                        excel_files=[],
                        enforce_limits=True,
                        input_df=input_df,
                    ),
                    timeout=_timeout_s(),
                )
            except asyncio.TimeoutError:
                await _finish_skill_run(
                    run_id, status="error",
                    error=f"Timed out after {_timeout_s()}s",
                )
                yield _fail(
                    body["name"], data.path,
                    f"Script exceeded the {_timeout_s()}s execution limit and was stopped.",
                )
                return
            finally:
                await slot.__aexit__(None, None, None)

            rows = int(getattr(df, "shape", [0])[0]) if df is not None else 0
            columns = list(map(str, getattr(df, "columns", []))) if df is not None else []
            preview = _safe_preview(df)

            summary = (
                f"Ran script '{file.get('path', data.path)}' from skill '{body['name']}' "
                f"under user {user_id or 'unknown'}: {rows} rows x {len(columns)} cols"
                + (f" via {len(queries)} query(ies)." if queries else ".")
            )

            await _finish_skill_run(
                run_id, status="success", rows=rows,
                stdout=(stdout or "").strip() or None,
            )

            # Build a composable step/visualization exactly like create_data so the
            # agent can assemble skill results into a dashboard via create_artifact.
            # Fully fail-soft: any error here leaves the original (raw-rows) output
            # path completely untouched (back-compat).
            viz_formatted = None
            viz_data_model = None
            viz_view = None
            viz_code = None
            # Prefer the agent-supplied descriptive title so repeated runs of the
            # same skill (e.g. pareto for artist / genre / country) produce
            # distinguishable steps — otherwise every step is titled the bare
            # skill name, the planner can't tell them apart in available_steps,
            # and it re-runs instead of assembling them into a dashboard.
            query_title = (
                (data.title.strip() if getattr(data, "title", None) and data.title.strip() else None)
                or (body.get("name") or f"{data.skill} — {file.get('path', data.path)}")
            )
            try:
                if df is not None and rows > 0:
                    viz_formatted, viz_data_model, viz_view = _build_skill_viz(
                        df, executor, query_title
                    )
                    if viz_formatted and viz_data_model and viz_view:
                        # Readable code block: the SQL passed (if any) + the skill script.
                        sql_block = (data.sql.strip() if (data.sql and data.sql.strip()) else None)
                        parts = []
                        if sql_block:
                            parts.append(f"-- SQL\n{sql_block}")
                        parts.append(f"# Skill script: {file.get('path', data.path)}\n{code}")
                        viz_code = "\n\n".join(parts)
                        # Emit early so agent_v2 creates the Query/Step/Visualization
                        # (one per run_skill_file call — state is reset per tool call).
                        yield ToolProgressEvent(
                            type="tool.progress",
                            payload={
                                "stage": "data_model_type_determined",
                                "data_model_type": viz_data_model["type"],
                                "query_title": query_title,
                            },
                        )
                    else:
                        viz_formatted = viz_data_model = viz_view = None
            except Exception as e:  # never break the tool on viz inference
                logger.warning(f"run_skill_file: skipping composable viz: {e}")
                viz_formatted = viz_data_model = viz_view = viz_code = None

            output = RunSkillFileOutput(
                success=True,
                skill=body["name"],
                path=file.get("path", data.path),
                rows=rows,
                columns=columns,
                preview=preview,
                stdout=(stdout or "").strip() or None,
                message=None,
            )
            output_payload = output.model_dump()
            # Additive composable fields (read by agent_v2's create_data-style
            # final-write handler). Omitted entirely when no usable viz was built.
            if viz_formatted and viz_data_model and viz_view:
                output_payload["success"] = True
                output_payload["code"] = viz_code
                output_payload["data"] = viz_formatted
                output_payload["data_model"] = viz_data_model
                output_payload["view"] = viz_view
                output_payload["view_options"] = viz_view
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": output_payload,
                    "observation": {
                        "summary": summary,
                        "skill": body["name"],
                        "path": file.get("path", data.path),
                        "rows": rows,
                        "columns": columns,
                        "preview": preview,
                        "stdout": (stdout or "").strip(),
                        "queries": queries,
                    },
                },
            )
        except (UnsafePythonError, UnsafeSQLError) as e:
            # Security gate fired — report as a clean, non-fatal tool result.
            await _finish_skill_run(run_id, status="blocked", error=str(e))
            yield ToolEndEvent(
                type="tool.end",
                payload={
                    "output": RunSkillFileOutput(
                        success=False,
                        skill=data.skill,
                        path=data.path,
                        message=f"Blocked by sandbox security gate: {e}",
                    ).model_dump(),
                    "observation": {
                        "summary": f"Script blocked by sandbox security gate: {e}",
                        "error": {"type": "security_blocked", "message": str(e)},
                    },
                },
            )
        except Exception as e:
            logger.exception(f"run_skill_file failed: {e}")
            await _finish_skill_run(run_id, status="error", error=str(e))
            yield ToolErrorEvent(
                type="tool.error",
                payload={"error": f"Run failed: {e}", "code": "RUN_FAILED"},
            )
            return


async def _org_deck_theme(db, org_id: str) -> Optional[Dict[str, Any]]:
    """Phase 4 — the org's brand deck theme from organization_settings.config.

    Shape: {"primary","accent","bg","font"} (hex without '#'). Returns None when
    unset. Fail-soft: never raises into the tool.
    """
    try:
        from sqlalchemy import select
        from app.models.organization_settings import OrganizationSettings

        res = await db.execute(
            select(OrganizationSettings).where(
                OrganizationSettings.organization_id == str(org_id)
            )
        )
        row = res.scalar_one_or_none()
        cfg = getattr(row, "config", None) or {}
        theme = cfg.get("deck_theme") if isinstance(cfg, dict) else None
        if isinstance(theme, dict) and theme:
            return {k: v for k, v in theme.items() if isinstance(v, (str, int))}
    except Exception as e:  # noqa: BLE001
        logger.warning("run_skill_file: org deck theme lookup failed: %s", e)
    return None


async def _run_input_query(ds_clients: dict, data_source, sql: str):
    """Run `sql` on a ds client and return the rows as a pandas DataFrame.

    Resolves the client: `data_source` (if given) matches a ds_clients key, else
    the first available client. Clients' `execute_query(sql)` returns a DataFrame.
    Fail-soft: any error (no client, query failure, build failure) logs a warning
    and returns None so the skill still runs without input_df.
    """
    try:
        if not ds_clients:
            logger.warning("run_skill_file: sql provided but no ds_clients available")
            return None

        # Client keys are "<DataSourceName>:<connection>" (e.g.
        # "Music Store:postgresql-1"). Resolve in order: exact key, then prefix
        # match on the data-source-name part before ':', then case-insensitive,
        # then (only if no data_source given) the first client. With multiple
        # active sources, NEVER silently fall through to an arbitrary client when
        # a data_source was named — that runs the SQL on the wrong DB.
        client = None
        if data_source:
            if data_source in ds_clients:
                client = ds_clients[data_source]
            else:
                ds_l = data_source.strip().lower()
                for key, c in ds_clients.items():
                    name = str(key).split(":", 1)[0].strip().lower()
                    if name == ds_l or str(key).strip().lower() == ds_l:
                        client = c
                        break
                if client is None:
                    logger.warning(
                        f"run_skill_file: data_source '{data_source}' not found "
                        f"among {list(ds_clients.keys())}; cannot run input query."
                    )
                    return None
        else:
            client = next(iter(ds_clients.values()), None)

        if client is None or "execute_query" not in dir(client):
            logger.warning("run_skill_file: resolved client cannot execute_query")
            return None

        # execute_query is synchronous — run off the event loop.
        result = await asyncio.to_thread(client.execute_query, sql)

        import pandas as pd

        if isinstance(result, pd.DataFrame):
            return result
        # Some clients may return rows (list of dicts/tuples) — coerce to a frame.
        return pd.DataFrame(result)
    except Exception as e:
        logger.warning(f"run_skill_file: input_df query failed, continuing without it: {e}")
        return None


def _fail(skill: str, path: str, message: str) -> ToolEndEvent:
    return ToolEndEvent(
        type="tool.end",
        payload={
            "output": RunSkillFileOutput(
                success=False, skill=skill, path=path, message=message
            ).model_dump(),
            "observation": {
                "summary": message,
                "error": {"type": "not_found", "message": message},
            },
        },
    )


def _build_skill_viz(df, executor, query_title: str):
    """Build a composable (data_model, view, formatted) triple from a skill df.

    Mirrors the create_data persistence contract WITHOUT an LLM:
      * formatted = StreamingCodeExecutor.format_df_for_widget(df) (widget_data shape)
      * data_model = a minimal {type, series} — bar_chart when the skill's
        item/value convention is present, else table.
      * view = build_view_from_data_model(...) (ViewSchema v2 dict).

    Never raises: any failure falls back to a plain table view (or None if even
    formatting is impossible) so the tool stays back-compatible.
    """
    try:
        formatted = executor.format_df_for_widget(df)
    except Exception as e:  # cannot format -> no composable viz
        logger.warning(f"run_skill_file: format_df_for_widget failed: {e}")
        return None, None, None

    cols = [
        str(c.get("field") or c.get("headerName"))
        for c in (formatted.get("columns") or [])
        if isinstance(c, dict) and (c.get("field") or c.get("headerName"))
    ]

    # Infer a minimal data_model. The skill convention is item/value -> bar.
    data_model = {"type": "table", "series": []}
    try:
        if "item" in cols and "value" in cols:
            data_model = {
                "type": "bar_chart",
                "series": [{"name": "value", "key": "item", "value": "value"}],
            }
    except Exception:
        data_model = {"type": "table", "series": []}

    # Build the ViewSchema v2 view; fall back to a bare table on any error.
    view_payload = None
    try:
        from app.ai.tools.implementations.create_data import build_view_from_data_model

        view_schema = build_view_from_data_model(
            data_model, title=query_title, palette_theme="default", available_columns=cols
        )
        view_payload = view_schema.model_dump(exclude_none=True) if view_schema else None
    except Exception as e:
        logger.warning(f"run_skill_file: build_view_from_data_model failed: {e}")
        view_payload = None

    if not view_payload:
        # Robust fallback — a valid v2 table view of whatever type we settled on.
        data_model = {"type": "table", "series": []}
        view_payload = {"version": "v2", "view": {"type": "table"}}

    return formatted, data_model, view_payload


def _safe_preview(df) -> list:
    """First N rows as JSON-safe records; never raises."""
    if df is None:
        return []
    try:
        import json
        head = df.head(_PREVIEW_ROWS)
        # Round-trip through pandas JSON to coerce numpy/Timestamp to native types.
        return json.loads(head.to_json(orient="records", date_format="iso"))
    except Exception:
        try:
            return df.head(_PREVIEW_ROWS).astype(str).to_dict(orient="records")
        except Exception:
            return []
