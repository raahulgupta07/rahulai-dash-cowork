"""Terminal-sandbox execution lane for FILE-producing skill scripts.

``run_skill_file``'s default lane runs a *data* script (``generate_df`` ->
DataFrame) in the AST-gated in-process sandbox, where file I/O is BLOCKED. This
lane runs a full *document* script (python-pptx / openpyxl / python-docx) inside
the isolated ``cityagent-terminal`` sandbox, where file I/O is allowed
(egress-locked network, tmpfs home). The script writes its output(s) into the
current directory; we pull each produced file out (base64 over a command, since
the sandbox file API is text-only), persist it as a downloadable ``File`` row +
``FileReference`` to the report, and return download references.

Security: only the script text ever enters the sandbox — never credentials. All
DB writes happen in a fresh isolated session keyed by string IDs, so nothing
here touches the agent's shared session or its (possibly expired) ORM objects.
"""

from __future__ import annotations

import base64
import logging
import os
import shlex
import uuid
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_MAX_FILES = 6
_MAX_BYTES = 25 * 1024 * 1024  # 25 MB per file
_OFFICE_EXTS = {".pptx", ".xlsx", ".docx", ".pdf", ".csv", ".png", ".jpg", ".jpeg", ".txt", ".md", ".html", ".json"}


def _timeout_s(default: int = 90) -> int:
    raw = os.environ.get("SKILL_EXEC_FILE_TIMEOUT_S")
    try:
        n = int(raw) if raw else default
        return n if n > 0 else default
    except (TypeError, ValueError):
        return default


async def _persist_files(
    produced: List[Tuple[str, bytes]],
    *,
    user_id: Optional[str],
    org_id: str,
    report_id: Optional[str],
    completion_id: Optional[str] = None,
    output_basename: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Write each (name, bytes) to uploads/files and create File(+FileReference).

    Fresh isolated session; string IDs only. Mirrors file_service.upload_file's
    flat storage (uploads/files/<uuid>_<name>) so GET /files/{id}/content serves it.

    When ``output_basename`` is set, produced document files (.pptx/.docx/.pdf/
    .xlsx/.csv) are renamed to ``<output_basename><ext>`` (chat/title-derived
    human filename); multiple outputs of the same extension get ``-2``/``-3``
    suffixes. Other extensions and no-basename keep the original basename. Any
    error deriving the name falls back to the original.
    """
    import mimetypes
    from app.settings.database import create_async_session_factory
    from app.models.file import File
    from app.models.report_file_association import report_file_association

    os.makedirs("uploads/files", exist_ok=True)
    saved: List[Dict[str, Any]] = []
    _RENAME_EXTS = {".pptx", ".docx", ".pdf", ".xlsx", ".csv"}
    _ext_seen: Dict[str, int] = {}
    maker = create_async_session_factory()
    async with maker() as db:
        # Phase 5 (HYBRID_PROJECTS): if this cowork report is scoped to a
        # Project (report.config['project_id']), also land produced files in
        # that project's folder. Least-invasive hook -- one extra lookup +
        # insert into the plain project_files link table, fail-soft.
        project_id = None
        try:
            from app.settings.hybrid_flags import flags as _proj_flags
            if report_id and _proj_flags.PROJECTS:
                from app.models.report import Report
                rpt = await db.get(Report, report_id)
                if rpt and isinstance(rpt.config, dict):
                    project_id = rpt.config.get("project_id")
        except Exception:  # noqa: BLE001 — never block file persistence on this
            project_id = None
        for name, raw in produced:
            chosen_name = name
            try:
                ext = os.path.splitext(name)[1]
                if output_basename and ext.lower() in _RENAME_EXTS:
                    n = _ext_seen.get(ext.lower(), 0) + 1
                    _ext_seen[ext.lower()] = n
                    suffix = "" if n == 1 else f"-{n}"
                    chosen_name = f"{output_basename}{suffix}{ext}"
            except Exception:  # noqa: BLE001 — fail-soft to original name
                chosen_name = name
            safe_name = os.path.basename(chosen_name) or "output.bin"
            unique = f"{uuid.uuid4()}_{safe_name}"
            loc = os.path.join("uploads", "files", unique)
            try:
                with open(loc, "wb") as fh:
                    fh.write(raw)
            except Exception as e:  # noqa: BLE001
                logger.warning("terminal_skill_exec: write %s failed: %s", loc, e)
                continue
            ct = mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
            db_file = File(
                filename=safe_name,
                content_type=ct,
                path=loc,
                user_id=user_id,
                organization_id=org_id,
            )
            db.add(db_file)
            await db.flush()
            fid = str(db_file.id)
            if report_id:
                # Attach to the report via the SAME m2m the Files & Outputs panel
                # reads (report_file_association) — GET /reports/{id}/files joins it.
                # completion_id ties the file to THIS turn so the chat bubble's
                # c.files (which filters by completion_id) renders a download chip.
                _vals = {"report_id": report_id, "file_id": fid}
                if completion_id:
                    _vals["completion_id"] = completion_id
                await db.execute(
                    report_file_association.insert().values(**_vals)
                )
            if project_id:
                try:
                    from app.models.project_file_association import project_file_association
                    await db.execute(
                        project_file_association.insert().values(project_id=project_id, file_id=fid)
                    )
                except Exception as e:  # noqa: BLE001 — fail-soft, file still saved to the report
                    logger.warning("terminal_skill_exec: project attach failed: %s", e)
            saved.append(
                {
                    "file_id": fid,
                    "filename": safe_name,
                    "content_type": ct,
                    "size": len(raw),
                    "download_url": f"/api/files/{fid}/content",
                }
            )
        if saved:
            await db.commit()
    return saved


def _env_prefix(env: Optional[Dict[str, str]]) -> str:
    """Build a safe `KEY=val KEY2=val2 ` shell prefix from non-secret config.

    Keys must be [A-Z0-9_]; values are shell-quoted. Never pass credentials here —
    the sandbox is credential-free by design; this is for skill prefs only.
    """
    if not env:
        return ""
    parts = []
    for k, v in env.items():
        ks = "".join(c for c in str(k).upper() if c.isalnum() or c == "_")
        if not ks:
            continue
        parts.append(f"{ks}={shlex.quote(str(v))}")
    return (" ".join(parts) + " ") if parts else ""


async def run_file_skill(
    *,
    code: str,
    user_id: Optional[str],
    org_id: str,
    report_id: Optional[str],
    completion_id: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    timeout_s: Optional[int] = None,
    visual_qa: bool = False,
    output_basename: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], str, Optional[str], List[Dict[str, Any]]]:
    """Run a file-producing skill script in the terminal sandbox and persist outputs.

    Returns (files, stdout, error, qa_issues). ``files`` = list of
    {file_id, filename, content_type, size, download_url}. ``error`` is None on
    success, else a short reason string (sandbox_unavailable / timed_out /
    script_error / no_output_files / persist_failed). ``qa_issues`` = deterministic
    layout-lint findings on produced .pptx (empty unless visual_qa=True).
    """
    from app.ai.code_execution.terminal_client import TerminalClient

    to = timeout_s or _timeout_s()
    c = TerminalClient()
    try:
        if not await c.health():
            return [], "", "sandbox_unavailable", []
    except Exception as e:  # noqa: BLE001
        return [], "", f"sandbox_unavailable: {e}", []

    uid = str(user_id or "anon")
    rid = str(report_id or "scratch")
    ws = await c.ensure_workspace(uid, rid)

    # Isolated per-run output dir; the script's cwd = that dir so bare relative
    # writes (Presentation.save("deck.pptx")) land there.
    run_tag = uuid.uuid4().hex[:12]
    out_rel = f"output/{run_tag}"
    q_out = shlex.quote(out_rel)
    await c.run_in_workspace(ws, f"mkdir -p {q_out}", overall_timeout=15)
    await c.write_ws_file(ws, f"{out_rel}/_skill.py", code)

    r = await c.run_in_workspace(
        ws, f"cd {q_out} && {_env_prefix(env)}python _skill.py", overall_timeout=to
    )
    stdout = TerminalClient.output_text(r) or ""
    if r.get("timed_out"):
        return [], stdout, f"timed_out after {to}s", []
    if (r.get("exit_code") or 0) != 0:
        return [], stdout, f"script_error exit={r.get('exit_code')}: {stdout[-400:]}", []

    # List produced files (dirs excluded via -p filter; skip the script itself).
    lst = await c.run_in_workspace(
        ws,
        f"cd {q_out} && ls -1p | grep -v '/$' | grep -v '^_skill\\.py$'",
        overall_timeout=20,
    )
    names = [
        n.strip()
        for n in (TerminalClient.output_text(lst) or "").splitlines()
        if n.strip()
    ]
    if not names:
        return [], stdout, "no_output_files", []

    produced: List[Tuple[str, bytes]] = []
    for name in names[:_MAX_FILES]:
        ext = os.path.splitext(name)[1].lower()
        if ext and ext not in _OFFICE_EXTS:
            logger.info("terminal_skill_exec: skip non-document output %s", name)
            continue
        # Size guard first (avoid base64-ing a huge file).
        szr = await c.run_in_workspace(
            ws, f"cd {q_out} && wc -c < {shlex.quote(name)}", overall_timeout=15
        )
        try:
            size = int((TerminalClient.output_text(szr) or "0").strip().split()[0])
        except Exception:  # noqa: BLE001
            size = 0
        if size <= 0 or size > _MAX_BYTES:
            logger.warning("terminal_skill_exec: skip %s size=%s", name, size)
            continue
        b64cmd = (
            f"cd {q_out} && python -c \"import base64,sys;"
            f"sys.stdout.write(base64.b64encode(open({name!r},'rb').read()).decode())\""
        )
        br = await c.run_in_workspace(ws, b64cmd, overall_timeout=30)
        b64 = (TerminalClient.output_text(br, kind="stdout") or "").strip()
        try:
            raw = base64.b64decode(b64)
        except Exception as e:  # noqa: BLE001
            logger.warning("terminal_skill_exec: b64 decode failed for %s: %s", name, e)
            continue
        if not raw or len(raw) > _MAX_BYTES:
            continue
        produced.append((name, raw))

    if not produced:
        return [], stdout, "no_output_files", []

    # Phase 2 — deterministic layout QA on produced .pptx (off-edge / overlap /
    # overflow / empty). Fail-soft: never blocks the download.
    qa_issues: List[Dict[str, Any]] = []
    if visual_qa:
        try:
            from app.services.decks.deck_visual_qa import check_deck_bytes
            for name, raw in produced:
                if name.lower().endswith(".pptx"):
                    res = check_deck_bytes(raw)
                    for it in (res.get("issues") or []):
                        it = dict(it)
                        it["file"] = name
                        qa_issues.append(it)
        except Exception as e:  # noqa: BLE001
            logger.warning("terminal_skill_exec: visual QA failed: %s", e)

    try:
        saved = await _persist_files(
            produced, user_id=user_id, org_id=org_id, report_id=report_id,
            completion_id=completion_id, output_basename=output_basename,
        )
    except Exception as e:  # noqa: BLE001
        logger.exception("terminal_skill_exec: persist failed: %s", e)
        return [], stdout, f"persist_failed: {e}", qa_issues

    if not saved:
        return [], stdout, "persist_failed", qa_issues
    return saved, stdout, None, qa_issues
