"""Orchestrator-worker fan-out for subagents.

A complex/multi-source question is decomposed into <=N focused sub-questions;
each is handed to a clean-context research WORKER (``run_subtask``) that:

  1. asks the LLM for ONE read-only SELECT (+ which client key to run it on),
  2. runs it against ``ds_clients[key].execute_query(sql)`` (one retry on error,
     feeding the error back to the LLM),
  3. asks the LLM to distill the returned rows into a concise answer.

The orchestrator (``run_fanout``) fans the workers out concurrently behind a
Semaphore (the concurrency cap + bounded per-worker steps = the cost guard) and
then synthesizes the worker findings into one final answer.

GENUINE subagents: clean per-worker context, own data access, distilled return.
NOT full AgentV2 — no plan/execute/reflect loop, no nested tool use.

Everything here is async and NEVER raises: every public coroutine returns a safe
dict/list and logs failures via the module logger. The LLM ``inference`` call is
sync, so it is offloaded with ``asyncio.to_thread`` to avoid blocking the loop.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Reuse the robust JSON parse style from autotrain/qa_gen.py.
_FORBIDDEN_RE = re.compile(
    r"(?i)\b(insert|update|delete|drop|alter|truncate|create|grant)\b"
)
_FENCE_RE = re.compile(r"```[a-zA-Z]*\s*|\s*```")
_SELECT_RE = re.compile(r"(?is)^\s*(?:with\b.+?\)\s*)?select\b")

_MAX_ROWS = 50            # rows fed back to the LLM for distillation
_ANSWER_CAP = 1500        # max chars of a worker / synthesis answer
_DEFAULT_CAP = 4          # default max workers / sub-questions


# --------------------------------------------------------------------------- #
# JSON parsing (robust, mirrors autotrain/qa_gen.py)                          #
# --------------------------------------------------------------------------- #
def _strip_fences(s: Any) -> str:
    if not isinstance(s, str):
        return ""
    return _FENCE_RE.sub("", s).strip()


def _extract_json(raw: Any):
    """Best-effort extraction of the first JSON array/object from raw text."""
    if not isinstance(raw, str):
        return None
    text = _strip_fences(raw)
    starts = [i for i in (text.find("["), text.find("{")) if i != -1]
    if not starts:
        return None
    start = min(starts)
    open_ch = text[start]
    close_ch = "]" if open_ch == "[" else "}"
    depth = 0
    end = -1
    in_str = False
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    candidate = text[start:end] if end != -1 else text[start:]
    repaired = re.sub(r",(\s*[\]}])", r"\1", candidate)  # trailing-comma repair
    for attempt in (candidate, repaired):
        try:
            return json.loads(attempt)
        except Exception:
            continue
    return None


# --------------------------------------------------------------------------- #
# helpers                                                                      #
# --------------------------------------------------------------------------- #
def _is_read_only_select(sql: str) -> bool:
    """True only for a single read-only SELECT (or WITH ... SELECT)."""
    if not isinstance(sql, str) or not sql.strip():
        return False
    if _FORBIDDEN_RE.search(sql):
        return False
    return bool(_SELECT_RE.match(sql.strip()))


def _pick_client(ds_clients: Dict[str, Any], key: Optional[str]):
    """Resolve a client by key; fall back to the first available client."""
    if not ds_clients:
        return None
    if key:
        client = ds_clients.get(key)
        if client is not None:
            return client
        # case-insensitive / prefix match (clients are often keyed "name:id")
        kl = str(key).strip().lower()
        for k, v in ds_clients.items():
            ks = str(k).lower()
            if ks == kl or ks.startswith(f"{kl}:") or kl.startswith(f"{ks}:"):
                return v
    try:
        return next(iter(ds_clients.values()))
    except Exception:
        return None


def _build_schema_hint(data_sources_or_clients) -> str:
    """Best-effort "table: col, col" lines (cap ~30 tables). Fail-soft -> ""."""
    lines: List[str] = []
    seen: set = set()

    def _add_table(name: str, cols: List[str]):
        if not name or name in seen:
            return
        seen.add(name)
        col_str = ", ".join([c for c in cols if c][:25])
        lines.append(f"{name}: {col_str}" if col_str else f"{name}")

    try:
        # dict of clients -> use get_schemas() per client (cheap-ish, best-effort)
        if isinstance(data_sources_or_clients, dict):
            for client in data_sources_or_clients.values():
                if len(lines) >= 30:
                    break
                try:
                    tables = client.get_schemas() if hasattr(client, "get_schemas") else []
                except Exception:
                    tables = []
                for t in tables or []:
                    if len(lines) >= 30:
                        break
                    name = getattr(t, "name", None) or (t.get("name") if isinstance(t, dict) else None)
                    cols_raw = getattr(t, "columns", None)
                    if cols_raw is None and isinstance(t, dict):
                        cols_raw = t.get("columns")
                    cols = []
                    for c in (cols_raw or []):
                        cn = getattr(c, "name", None) or (c.get("name") if isinstance(c, dict) else None)
                        if cn:
                            cols.append(str(cn))
                    if name:
                        _add_table(str(name), cols)
            return "\n".join(lines)

        # iterable of DataSource -> read its DataSourceTable rows
        for ds in (data_sources_or_clients or []):
            if len(lines) >= 30:
                break
            tables = getattr(ds, "tables", None) or []
            for dst in tables:
                if len(lines) >= 30:
                    break
                # Skip inactive tables when the flag is present.
                if getattr(dst, "is_active", True) is False:
                    continue
                name = getattr(dst, "name", None)
                cols: List[str] = []
                try:
                    prompt_table = dst.to_prompt_table()
                    name = getattr(prompt_table, "name", None) or name
                    for c in getattr(prompt_table, "columns", None) or []:
                        cn = getattr(c, "name", None)
                        if cn:
                            cols.append(str(cn))
                except Exception:
                    # legacy/raw columns JSON fallback
                    for c in (getattr(dst, "columns", None) or []):
                        cn = c.get("name") if isinstance(c, dict) else getattr(c, "name", None)
                        if cn:
                            cols.append(str(cn))
                if name:
                    _add_table(str(name), cols)
    except Exception as e:  # pragma: no cover - fail-soft
        logger.debug("subagent _build_schema_hint failed: %s", e)
        return "\n".join(lines)

    return "\n".join(lines)


async def _llm_infer(model, prompt: str) -> str:
    """Offload the sync LLM.inference onto a thread. Never raises -> ''."""
    try:
        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker

        def _run() -> str:
            llm = LLM(model, usage_session_maker=async_session_maker)
            return llm.inference(
                prompt,
                usage_scope="subagent",
                should_record=True,
            )

        out = await asyncio.to_thread(_run)
        out = out if isinstance(out, str) else (str(out) if out is not None else "")
        # Per-run token budget accounting (HYBRID_RUN_BUDGET) — no-op when no
        # budget is active for this run. Fail-soft; estimate is chars/4.
        try:
            from app.ai.runner import run_budget as _rb
            _rb.add_usage(prompt, out)
        except Exception:
            pass
        return out
    except Exception as e:
        logger.warning("subagent LLM inference failed: %s", e)
        return ""


async def _run_query(client, sql: str):
    """Run sync execute_query off-thread. Returns (ok, df_or_none, error_str)."""
    try:
        df = await asyncio.to_thread(client.execute_query, sql)
        return True, df, ""
    except Exception as e:
        return False, None, str(e)


def _df_preview(df) -> str:
    """Compact JSON-ish preview of df.head(_MAX_ROWS). Fail-soft -> ''."""
    try:
        head = df.head(_MAX_ROWS)
        records = head.to_dict(orient="records")
        text = json.dumps(records, default=str)
        return text[:6000]
    except Exception:
        try:
            return str(df)[:6000]
        except Exception:
            return ""


# --------------------------------------------------------------------------- #
# worker                                                                       #
# --------------------------------------------------------------------------- #
async def run_subtask(
    *,
    sub_question: str,
    model,
    ds_clients: Dict[str, Any],
    schema_hint: str = "",
    max_steps: int = 2,
    prior_context: str = "",
) -> dict:
    """Mini-analyst for ONE focused question.

    Bounded: <=2 LLM calls + <=2 queries. Returns a safe dict; never raises.
    """
    result = {
        "question": sub_question,
        "answer": "",
        "sql": "",
        "ok": False,
        "error": "",
    }
    ds_clients = ds_clients or {}
    keys = list(ds_clients.keys())

    # No data access at all -> LLM best-effort answer, ok=False.
    if not keys:
        # Fold in any teammate hand-off context so a dependent role (e.g. a
        # Reviewer polishing a Lead's answer) actually sees the upstream work —
        # the schema-hint hand-off is dropped on the no-data path. Default "" ->
        # byte-identical for every existing caller.
        _ctx_block = (
            f"\n\nContext from your teammates — build on this, do not ask for it:\n{prior_context}\n"
            if prior_context else ""
        )
        prompt = (
            "You are a research assistant. Answer the question as best you can "
            "from general knowledge; you have NO data access for this run."
            + _ctx_block +
            f"\n\nQuestion: {sub_question}\n\n"
            "Give a short, direct answer (<= 600 chars). If you genuinely cannot "
            "answer without data, say so plainly."
        )
        ans = await _llm_infer(model, prompt)
        result["answer"] = (ans or "No data source was available to answer this sub-question.")[:_ANSWER_CAP]
        result["error"] = "no data clients available"
        return result

    # ---- step 1: LLM emits ONE read-only SELECT + client key ---------------- #
    schema_block = f"\nAvailable tables (schema hint):\n{schema_hint}\n" if schema_hint else ""
    sql_prompt = (
        "You are a careful SQL analyst answering ONE focused question by querying "
        "a SQL data source.\n"
        f"Available client keys: {keys}\n"
        f"{schema_block}\n"
        f"Question: {sub_question}\n\n"
        "Emit ONE read-only SELECT (a single statement; you MAY use a leading "
        "WITH ... clause). Do NOT use INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE/"
        "CREATE/GRANT. Use only the table/column names from the schema hint when "
        "given.\n"
        'Respond ONLY with a JSON object: {"sql": "SELECT ...", "client": "<one of the keys>"}.'
    )
    raw = await _llm_infer(model, sql_prompt)
    parsed = _extract_json(raw)
    sql = ""
    client_key = None
    if isinstance(parsed, dict):
        sql = _strip_fences(parsed.get("sql") or parsed.get("query") or "")
        client_key = parsed.get("client") or parsed.get("client_key") or parsed.get("key")

    df = None
    last_error = ""
    if sql and _is_read_only_select(sql):
        client = _pick_client(ds_clients, client_key)
        if client is None or not hasattr(client, "execute_query"):
            last_error = "no usable client resolved"
        else:
            result["sql"] = sql
            ok, df, err = await _run_query(client, sql)
            if not ok:
                last_error = err
                # ---- one retry: feed the error back to the LLM ------------- #
                retry_prompt = (
                    "Your previous SQL failed. Fix it and return a corrected "
                    "single read-only SELECT.\n"
                    f"Available client keys: {keys}\n"
                    f"{schema_block}\n"
                    f"Question: {sub_question}\n"
                    f"Previous SQL:\n{sql}\n"
                    f"Error:\n{err}\n\n"
                    'Respond ONLY with JSON: {"sql": "SELECT ...", "client": "<key>"}.'
                )
                raw2 = await _llm_infer(model, retry_prompt)
                parsed2 = _extract_json(raw2)
                if isinstance(parsed2, dict):
                    sql2 = _strip_fences(parsed2.get("sql") or parsed2.get("query") or "")
                    key2 = parsed2.get("client") or parsed2.get("client_key") or client_key
                    if sql2 and _is_read_only_select(sql2):
                        client2 = _pick_client(ds_clients, key2)
                        if client2 is not None and hasattr(client2, "execute_query"):
                            result["sql"] = sql2
                            ok2, df2, err2 = await _run_query(client2, sql2)
                            if ok2:
                                df = df2
                                last_error = ""
                            else:
                                last_error = err2
    else:
        last_error = "no read-only SELECT could be produced"

    # ---- step 2: distill rows -> concise answer ----------------------------- #
    if df is not None:
        preview = _df_preview(df)
        distill_prompt = (
            "You are a data analyst. Using ONLY the query result below, answer the "
            "question concisely and concretely (cite the actual numbers / names).\n\n"
            f"Question: {sub_question}\n"
            f"SQL used:\n{result['sql']}\n"
            f"Result rows (up to {_MAX_ROWS}, JSON):\n{preview}\n\n"
            "Answer in <= 1500 characters. Do not invent values not present in the rows."
        )
        ans = await _llm_infer(model, distill_prompt)
        if ans:
            result["answer"] = ans[:_ANSWER_CAP]
            result["ok"] = True
            result["error"] = ""
            return result
        last_error = last_error or "distillation produced no answer"

    # ---- fallback: LLM best-effort, ok=False -------------------------------- #
    fallback_prompt = (
        "You are a research assistant. A SQL query for this sub-question did not "
        "succeed. Give your best brief answer from general reasoning and note that "
        "it is not grounded in the data.\n\n"
        f"Question: {sub_question}\n"
        f"(SQL issue: {last_error or 'unknown'})\n\n"
        "Answer in <= 600 chars."
    )
    ans = await _llm_infer(model, fallback_prompt)
    result["answer"] = (ans or "Could not answer this sub-question from the data.")[:_ANSWER_CAP]
    result["ok"] = False
    result["error"] = last_error or "query did not succeed"
    return result


# --------------------------------------------------------------------------- #
# critic + bounded recursive verify (HYBRID_RECURSIVE)                         #
# --------------------------------------------------------------------------- #
_DEFAULT_VERIFY_RETRIES = 2   # extra attempts after the first (=> <=3 runs)
_MAX_VERIFY_RETRIES = 3       # hard ceiling — never loop more than this


async def critique_finding(*, model, question: str, result: dict) -> dict:
    """Grade ONE worker finding for HARD errors only. Never raises.

    Returns {"passed": bool, "reason": str, "hint": str}. FAIL-OPEN: any parse
    problem or empty critic reply -> passed=True (the critic must never block a
    finding it could not actually evaluate).
    """
    answer = str((result or {}).get("answer", "") or "").strip()
    sql = str((result or {}).get("sql", "") or "").strip()
    ok = bool((result or {}).get("ok", False))

    # Deterministic fast-fail: no answer at all is unambiguously bad.
    if not answer:
        return {
            "passed": False,
            "reason": "empty finding",
            "hint": "produce a concrete answer grounded in a SQL result",
        }

    prompt = (
        "You are a STRICT reviewer checking ONE research finding for HARD errors "
        "only. Fail ONLY when there is a concrete defect:\n"
        "- it says it could not answer / had no data / is not grounded in data\n"
        "- the SQL is empty or clearly does not match the question\n"
        "- the answer is for the wrong entity / time window / metric\n"
        "- it states numbers with no SQL backing them\n"
        "Do NOT fail for style, length, or taste. When in doubt, PASS.\n\n"
        f"Question: {question}\n"
        f"SQL used: {sql or '(none)'}\n"
        f"Grounded in data: {ok}\n"
        f"Finding: {answer[:1200]}\n\n"
        'Respond ONLY with JSON: {"verdict":"pass"|"fail","reason":"<short>",'
        '"hint":"<what to fix, only if fail>"}.'
    )
    raw = await _llm_infer(model, prompt)
    parsed = _extract_json(raw)
    if not isinstance(parsed, dict):
        return {"passed": True, "reason": "critic unparsed (fail-open)", "hint": ""}
    verdict = str(parsed.get("verdict") or parsed.get("status") or "").strip().lower()
    passed = (
        parsed.get("passed") is True
        or verdict in {"pass", "passed", "ok", "valid", "yes", "true", "accept"}
    )
    return {
        "passed": passed,
        "reason": str(parsed.get("reason", "") or "")[:300],
        "hint": str(parsed.get("hint", "") or "")[:300],
    }


async def run_subtask_verified(
    *,
    sub_question: str,
    model,
    ds_clients: Dict[str, Any],
    schema_hint: str = "",
    max_steps: int = 2,
    max_retries: int = _DEFAULT_VERIFY_RETRIES,
    critic_model=None,
) -> dict:
    """``run_subtask`` wrapped in a bounded critic-retry loop.

    Each attempt's finding is graded by ``critique_finding``; a HARD-error
    finding is re-run with the reviewer note appended, up to ``max_retries``
    extra attempts. Returns the same dict as ``run_subtask`` plus:
      - ``verified`` (bool): finding passed the critic
      - ``attempts`` (int): how many worker runs happened
      - ``critic_reason`` (str): last critic reason (why it failed, if unverified)

    Never raises. With no data clients there is nothing to re-query, so retries
    are skipped (one best-effort run only).
    """
    critic_model = critic_model or model
    try:
        max_retries = int(max_retries)
    except Exception:
        max_retries = _DEFAULT_VERIFY_RETRIES
    max_retries = max(0, min(max_retries, _MAX_VERIFY_RETRIES))
    if not ds_clients:
        max_retries = 0  # no data to re-query -> retrying is pure token burn

    attempts = 0
    note = ""
    last: dict = {}
    last_reason = ""
    while attempts <= max_retries:
        q = sub_question
        if note:
            q = f"{sub_question}\n(Reviewer note from the previous attempt: {note})"
        res = await run_subtask(
            sub_question=q,
            model=model,
            ds_clients=ds_clients,
            schema_hint=schema_hint,
            max_steps=max_steps,
        )
        attempts += 1
        last = res
        verdict = await critique_finding(
            model=critic_model, question=sub_question, result=res
        )
        last_reason = verdict.get("reason", "") or ""
        if bool(res.get("ok")) and verdict.get("passed", True):
            res["verified"] = True
            res["attempts"] = attempts
            res["critic_reason"] = last_reason
            return res
        # failed -> carry the reviewer hint into the next attempt
        note = verdict.get("hint") or verdict.get("reason") or res.get("error") or ""

    last = last or {"question": sub_question, "answer": "", "sql": "", "ok": False, "error": ""}
    last["verified"] = False
    last["attempts"] = attempts
    last["critic_reason"] = last_reason or last.get("error", "") or "did not pass review"
    return last


# --------------------------------------------------------------------------- #
# decompose                                                                    #
# --------------------------------------------------------------------------- #
async def decompose(
    *,
    question: str,
    model,
    schema_hint: str = "",
    max_parts: int = 4,
) -> List[str]:
    """Split a complex/multi-source question into <=max_parts focused subs.

    Simple question -> [question]. Robust JSON array parse. Never raises.
    """
    q = (question or "").strip()
    if not q:
        return [question]
    try:
        schema_block = f"\nAvailable tables (schema hint):\n{schema_hint}\n" if schema_hint else ""
        prompt = (
            "You are an analysis planner. Break the user's question into the SMALLEST "
            "set of focused, self-contained sub-questions that can each be answered by "
            "a single SQL query. If the question is already simple/atomic, return it "
            "unchanged as the only element.\n"
            f"Return at most {max_parts} sub-questions.\n"
            f"{schema_block}\n"
            f"Question: {q}\n\n"
            'Respond ONLY with a JSON array of strings, e.g. ["sub-question 1", "sub-question 2"].'
        )
        raw = await _llm_infer(model, prompt)
        parsed = _extract_json(raw)
        subs: List[str] = []
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, str) and item.strip():
                    subs.append(item.strip())
                elif isinstance(item, dict):
                    v = item.get("question") or item.get("sub_question") or item.get("q")
                    if isinstance(v, str) and v.strip():
                        subs.append(v.strip())
        if not subs:
            return [q]
        return subs[: max(1, max_parts)]
    except Exception as e:
        logger.warning("subagent decompose failed: %s", e)
        return [q]


# --------------------------------------------------------------------------- #
# orchestrator                                                                 #
# --------------------------------------------------------------------------- #
async def run_fanout(
    *,
    db=None,
    organization,
    user=None,
    model,
    ds_clients: Dict[str, Any],
    data_sources=None,
    question: str,
    max_workers: int = 4,
    max_steps: int = 2,
) -> dict:
    """Decompose -> fan out workers (capped) -> synthesize one final answer.

    Never raises; returns a safe dict.
    """
    ds_clients = ds_clients or {}
    out = {
        "answer": "",
        "subtasks": [],
        "workers": 0,
        "errors": [],
    }
    try:
        # 1) schema hint (prefer the richer DataSource path, else clients) ----- #
        schema_hint = ""
        try:
            if data_sources:
                schema_hint = _build_schema_hint(data_sources)
            if not schema_hint and ds_clients:
                schema_hint = _build_schema_hint(ds_clients)
        except Exception as e:
            logger.debug("subagent schema hint build failed: %s", e)
            schema_hint = ""

        # 2) decompose, cap to max_workers ------------------------------------ #
        cap = max(1, min(int(max_workers or _DEFAULT_CAP), _DEFAULT_CAP))
        subs = await decompose(
            question=question, model=model, schema_hint=schema_hint, max_parts=cap
        )
        subs = subs[:cap]
        out["workers"] = len(subs)

        # 3) fan out with a concurrency cap (the cost guard) ------------------ #
        sem = asyncio.Semaphore(min(cap, 4))

        async def _guarded(sub_q: str) -> dict:
            async with sem:
                return await run_subtask(
                    sub_question=sub_q,
                    model=model,
                    ds_clients=ds_clients,
                    schema_hint=schema_hint,
                    max_steps=max_steps,
                )

        gathered = await asyncio.gather(
            *[_guarded(s) for s in subs], return_exceptions=True
        )
        subtasks: List[dict] = []
        for sub_q, res in zip(subs, gathered):
            if isinstance(res, Exception):
                logger.warning("subagent worker raised: %s", res)
                subtasks.append(
                    {
                        "question": sub_q,
                        "answer": "",
                        "sql": "",
                        "ok": False,
                        "error": str(res),
                    }
                )
            else:
                subtasks.append(res)
        out["subtasks"] = subtasks
        out["errors"] = [t["error"] for t in subtasks if t.get("error")]

        # 4) synthesize ------------------------------------------------------- #
        findings_lines = []
        for i, t in enumerate(subtasks, 1):
            status = "ok" if t.get("ok") else "partial/failed"
            findings_lines.append(
                f"[Finding {i}] ({status}) Q: {t.get('question', '')}\n"
                f"A: {t.get('answer', '')}"
            )
        findings = "\n\n".join(findings_lines) if findings_lines else "(no findings)"

        synth_prompt = (
            "You are the lead analyst. Combine the sub-findings from your research "
            "workers into ONE coherent, concise answer to the original question. "
            "Cite which sub-finding each part comes from (e.g. 'per Finding 1'). If a "
            "finding failed or is uncertain, say so rather than inventing data.\n\n"
            f"Original question: {question}\n\n"
            f"Worker sub-findings:\n{findings}\n\n"
            "Final answer (<= 1500 characters):"
        )
        final = await _llm_infer(model, synth_prompt)
        if not final:
            # Fall back to concatenating the worker answers so we still return something.
            final = "\n\n".join(
                [f"- {t.get('question','')}: {t.get('answer','')}" for t in subtasks]
            )
        out["answer"] = (final or "")[:_ANSWER_CAP]
        return out
    except Exception as e:  # pragma: no cover - top-level safety net
        logger.exception("subagent run_fanout failed: %s", e)
        out["errors"].append(str(e))
        if not out["answer"]:
            out["answer"] = ""
        return out


# --------------------------------------------------------------------------- #
# team fan-out (HYBRID_SUBAGENT_TEAM) — role specialists in parallel           #
# --------------------------------------------------------------------------- #
_TEAM_CAP = 6            # hard ceiling on roles spawned per team
_ROLE_SKILL_CAP = 12     # max department skills injected per role


async def _skills_for_department(
    db,
    *,
    organization_id: Optional[str],
    user_id: Optional[str],
    department: Optional[str],
    limit: int = _ROLE_SKILL_CAP,
) -> List[Dict[str, Any]]:
    """Resolve a role's skill subset = visible skills whose ``category`` matches
    the role's department (case-insensitive). Fail-soft -> []. No department (or
    no match) -> [] so the role simply runs without a department skill hint.
    """
    dept = (department or "").strip().lower()
    if not dept or db is None:
        return []
    try:
        from app.ai.skills.loader import list_visible_skills

        skills = await list_visible_skills(
            db,
            organization_id=organization_id,
            user_id=user_id,
            for_model=True,
        )
    except Exception as e:  # never break the team on a skills read
        logger.debug("team skills-for-department read failed: %s", e)
        return []

    out: List[Dict[str, Any]] = []
    for s in skills or []:
        cat = str((s.get("category") or "")).strip().lower()
        if cat == dept:
            out.append(s)
        if len(out) >= limit:
            break
    return out


def _skills_hint(department: Optional[str], skills: List[Dict[str, Any]]) -> str:
    """Compact "relevant department skills" block appended to a role's schema
    hint so the worker biases toward the department's vetted procedures."""
    if not skills:
        return ""
    lines = [f"\nRelevant skills for this role (department: {department}):"]
    for s in skills:
        name = str(s.get("name") or "").strip()
        desc = str(s.get("description") or "").strip()
        if name:
            lines.append(f"- {name}: {desc}" if desc else f"- {name}")
    return "\n".join(lines)


async def run_team_fanout(
    *,
    runtime_ctx: Dict[str, Any],
    roles: List[Dict[str, Any]],
    on_event=None,
) -> dict:
    """Spawn role specialists concurrently, each in its OWN runtime_ctx copy with
    ``subagent_depth`` incremented and scoped to its department's skills.

    Each ``role`` = ``{key, name, department, task, tool?, depends_on?}``. Roles
    with no ``depends_on`` run first (wave 1, in parallel); roles WITH
    ``depends_on`` run in wave 2 (after wave 1 completes). ``on_event(role_key,
    status, detail)`` is fired for status in spawned/running/done/error (sync
    callback; fail-soft). Fail-soft per role: a role that throws -> status error,
    never crashes the team.

    Returns ``{roles:[{key,name,status,summary}], merged_summary}``. Never raises.
    """
    out: dict = {"roles": [], "merged_summary": ""}
    rc = runtime_ctx or {}
    roles = [r for r in (roles or []) if isinstance(r, dict)][:_TEAM_CAP]
    if not roles:
        return out

    # HYBRID_RUN_BUDGET (loop-engineering guardrail): begin a per-run token budget
    # so a runaway team can't burn the OpenRouter bill. When exhausted mid-run we
    # stop launching further waves and finalize best-so-far with a note. Fail-soft:
    # flag off / any error -> no budget active -> byte-identical (is_exhausted()
    # returns False when no budget was started).
    _budget_on = False
    try:
        from app.settings.hybrid_flags import flags as _bf
        if _bf.RUN_BUDGET:
            from app.ai.runner import run_budget as _rbudget
            try:
                _cap = int(rc.get("budget_tokens_max") or 0)
            except Exception:
                _cap = 0
            _rbudget.start_run_budget(_cap or None)
            _budget_on = True
    except Exception as e:
        logger.debug("run_team_fanout budget init failed: %s", e)
        _budget_on = False

    model = rc.get("model")
    ds_clients = rc.get("ds_clients") or {}
    db = rc.get("db")
    organization = rc.get("organization")
    user = rc.get("user")
    report = rc.get("report")
    organization_id = getattr(organization, "id", None)
    user_id = getattr(user, "id", None)

    try:
        parent_depth = int(rc.get("subagent_depth", 0) or 0)
    except Exception:
        parent_depth = 0
    child_depth = parent_depth + 1

    # HYBRID_AUTO_TEAM: let the LLM DESIGN the team from the task text (freely
    # composed roles, not the fixed department template) and pick each role's
    # skills by relevance to its goal. Fail-soft: flag off, an empty design, or
    # any error leaves `roles` untouched + `auto_team=False`, so the existing
    # department-template path runs unchanged (byte-identical when the flag is
    # off). The live-event shape is preserved — designed roles are mapped into
    # the same {key,name,department,task,depends_on} dict `_run_role` consumes.
    # A caller may pin an EXPLICIT roster (e.g. the OS Step-2 dept-exec Lead ->
    # Reviewer team) that must NOT be replaced by the AUTO_TEAM designer. Off by
    # default -> byte-identical for every existing caller.
    _explicit_roles = bool(rc.get("team_roles_explicit"))
    auto_team = False
    try:
        from app.settings.hybrid_flags import flags as _hf

        if _hf.AUTO_TEAM and not _explicit_roles:
            from app.ai.runner.team_designer import design_team

            task_text = ""
            try:
                task_text = str(getattr(rc.get("head_completion", None), "prompt", "") or "")
            except Exception:
                task_text = ""
            designed = await design_team(
                task_text,
                model=model,
                db=db,
                organization=organization,
                max_roles=_TEAM_CAP,
                allow_coder=False,  # v1.333.0: OpenHands coder role removed
            )
            if designed:
                roles = [
                    {
                        "key": r.get("name"),
                        "name": r.get("name"),
                        "department": "auto",
                        "task": r.get("goal"),
                        "depends_on": r.get("depends_on") or [],
                        "lane": r.get("lane"),
                    }
                    for r in designed
                ][:_TEAM_CAP]
                auto_team = True
    except Exception as e:  # never break the team on the designer
        logger.warning("run_team_fanout auto-team design failed: %s", e)
        auto_team = False

    # HYBRID_CANONICAL_ROLES (P2): normalize every assembled role onto a small,
    # stable taxonomy — fill a department left "auto"/blank. Preserves everything
    # explicit; fail-soft. Covers BOTH the auto-team and caller-supplied rosters.
    # Flag off → roles untouched → byte-identical.
    try:
        from app.settings.hybrid_flags import flags as _cf

        if _cf.CANONICAL_ROLES:
            from app.ai.runner.canonical_roles import enrich_roles

            roles = enrich_roles(
                roles, allow_coder=False  # v1.333.0: OpenHands coder role removed
            )
    except Exception as e:  # never break the team on canonicalization
        logger.warning("run_team_fanout canonical-roles enrich failed: %s", e)

    def _emit(role_key: str, status: str, detail: str = "") -> None:
        if on_event is None:
            return
        try:
            on_event(role_key, status, detail)
        except Exception as e:  # a broken sink must never break the team
            logger.debug("run_team_fanout on_event failed: %s", e)

    # Base schema hint (shared): prefer the richer DataSource path, else clients.
    base_hint = ""
    try:
        data_sources = getattr(report, "data_sources", None) if report else None
        if data_sources:
            base_hint = _build_schema_hint(data_sources)
        if not base_hint and ds_clients:
            base_hint = _build_schema_hint(ds_clients)
    except Exception as e:
        logger.debug("run_team_fanout schema hint failed: %s", e)
        base_hint = ""

    # Concurrency guard (the cost cap): min(4, cpu).
    try:
        import os as _os

        cpu = _os.cpu_count() or 2
    except Exception:
        cpu = 2
    sem = asyncio.Semaphore(max(1, min(4, cpu)))

    async def _run_role(
        role: Dict[str, Any], upstream: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        key = str(role.get("key") or role.get("name") or "role").strip() or "role"
        name = str(role.get("name") or key).strip() or key
        department = role.get("department")
        task = str(role.get("task") or "").strip()
        rec = {
            "key": key,
            "name": name,
            "department": department,
            "task": task,
            "skills": [],
            "canonical": role.get("canonical"),
            "status": "spawned",
            "summary": "",
        }
        _emit(key, "spawned", name)

        if not task:
            rec["status"] = "error"
            rec["summary"] = "no task provided"
            _emit(key, "error", "no task provided")
            return rec

        # A fresh runtime_ctx COPY per role with the depth bumped (re-entrancy
        # guard for any tool the role might reach). Shallow copy is enough — we
        # only override subagent_depth; shared handles (db/model/clients) stay.
        role_ctx = dict(rc)
        role_ctx["subagent_depth"] = child_depth

        # Resolve + inject the role's skill subset. Auto-team (LLM-designed
        # role) -> pick skills by relevance to the role's GOAL/task, reusing the
        # existing skill retrieval + ranking. Otherwise the existing
        # department-category filter (byte-identical when AUTO_TEAM is off).
        if auto_team:
            try:
                from app.ai.runner.team_designer import pick_skills_for_role

                skills = await pick_skills_for_role(
                    task,
                    db=db,
                    organization=organization,
                    user=user,
                    model=model,
                )
            except Exception as e:  # never break the role on skill picking
                logger.debug("auto-team pick_skills_for_role failed: %s", e)
                skills = []
        else:
            skills = await _skills_for_department(
                db,
                organization_id=organization_id,
                user_id=user_id,
                department=department,
            )
        # Surface up to 3 skill names on the record so the FE Team panel can show
        # each specialist's tools (matches the live-team mockup skill chips).
        try:
            rec["skills"] = [
                str(s.get("name"))
                for s in (skills or [])
                if isinstance(s, dict) and s.get("name")
            ][:3]
        except Exception:
            rec["skills"] = []
        role_hint = base_hint + _skills_hint(department, skills)

        # HYBRID_TEAM_HANDOFF (P3): a dependent role RECEIVES its predecessors'
        # outputs as context instead of running blind. `upstream` (built between
        # waves) maps a completed role's key/name -> its summary; we surface only
        # the ones THIS role declared in `depends_on`. Injected into the native
        # role_hint AND the coder instruction. Fail-soft; flag off / no upstream /
        # no matched dep -> empty block -> byte-identical.
        coder_instruction = task
        _native_handoff = ""
        try:
            from app.settings.hybrid_flags import flags as _hf2

            if _hf2.TEAM_HANDOFF and upstream:
                dep_raw = role.get("depends_on") or []
                if isinstance(dep_raw, str):
                    dep_raw = [dep_raw]
                seen_h: set = set()
                handoff_parts: List[str] = []
                for d in (dep_raw if isinstance(dep_raw, (list, tuple, set)) else []):
                    dk = str(d).strip().lower()
                    if not dk or dk in seen_h:
                        continue
                    seen_h.add(dk)
                    summ = upstream.get(dk)
                    if summ:
                        handoff_parts.append(f"[{str(d).strip()}]\n{summ}")
                if handoff_parts:
                    handoff_block = (
                        "\n\nUPSTREAM TEAMMATE OUTPUTS you depend on — build on "
                        "these, do not repeat their work; if one errored, note it "
                        "rather than inventing:\n\n"
                        + "\n\n".join(handoff_parts)
                        + "\n"
                    )
                    role_hint = role_hint + handoff_block
                    coder_instruction = handoff_block + "\n" + task
                    _native_handoff = handoff_block
        except Exception as e:  # never break a role on handoff
            logger.debug("team role '%s' handoff failed: %s", key, e)


        async with sem:
            _emit(key, "running", name)
            try:
                res = await run_subtask(
                    sub_question=task,
                    model=model,
                    ds_clients=ds_clients,
                    schema_hint=role_hint,
                    prior_context=_native_handoff,
                )
                answer = str((res or {}).get("answer", "") or "")
                ok = bool((res or {}).get("ok", False))
                rec["summary"] = answer
                rec["status"] = "done" if ok else "done"
                # Pass the FULL answer (no [:200] truncation) so a consumer
                # can render the role's whole markdown answer as its own live
                # block. on_event sinks are fail-soft (put_nowait/try-except),
                # so a longer detail cannot break them (the dept-router stream
                # handler + run_team.py tool bridge both just enqueue it).
                _emit(key, "done", answer)
            except Exception as e:  # fail-soft: one bad role never sinks the team
                logger.warning("team role '%s' failed: %s", key, e)
                rec["status"] = "error"
                rec["summary"] = f"role failed: {e}"
                _emit(key, "error", str(e))
        return rec

    def _has_deps(role: Dict[str, Any]) -> bool:
        dep = role.get("depends_on")
        if isinstance(dep, (list, tuple, set)):
            return len(dep) > 0
        return bool(dep)

    wave1 = [r for r in roles if not _has_deps(r)]
    wave2 = [r for r in roles if _has_deps(r)]
    # Degenerate case: every role declares a dependency -> run them all as one
    # wave rather than deadlocking on an empty wave 1.
    if not wave1 and wave2:
        wave1, wave2 = wave2, []

    records: List[Dict[str, Any]] = []
    # Handoff map (P3): completed role key/name -> summary, accumulated across
    # waves so a later wave's dependent role can be handed its predecessors'
    # outputs. Populated regardless of the flag (cheap); only READ when the flag
    # is on inside _run_role -> off = byte-identical.
    completed_outputs: Dict[str, str] = {}
    _budget_stopped = False
    for wi, wave in enumerate((wave1, wave2)):
        if not wave:
            continue
        # Budget gate BETWEEN waves: if the earlier wave already blew the token
        # budget, do NOT launch the next wave — finalize best-so-far. Fail-open
        # (no budget active -> never trips). Wave 1 always runs.
        if _budget_on and wi > 0:
            try:
                from app.ai.runner import run_budget as _rbchk
                if _rbchk.is_exhausted():
                    _budget_stopped = True
                    logger.info("run_team_fanout: token budget exhausted — stopping before wave %d", wi + 1)
                    break
            except Exception as e:
                logger.debug("run_team_fanout budget check failed: %s", e)
        upstream = completed_outputs if wi > 0 else None
        gathered = await asyncio.gather(
            *[_run_role(r, upstream) for r in wave], return_exceptions=True
        )
        for r, res in zip(wave, gathered):
            if isinstance(res, Exception):
                key = str(r.get("key") or r.get("name") or "role")
                logger.warning("team role gather raised: %s", res)
                records.append(
                    {"key": key, "name": str(r.get("name") or key),
                     "status": "error", "summary": str(res)}
                )
            else:
                records.append(res)
                summ = str((res or {}).get("summary", "") or "")
                if summ:
                    for label in (res.get("key"), res.get("name")):
                        lk = str(label or "").strip().lower()
                        if lk:
                            completed_outputs[lk] = summ

    out["roles"] = records

    # Merge the role summaries into one coherent brief. Synthesis is best-effort;
    # fall back to a plain concatenation so we always return something.
    findings_lines = []
    for i, t in enumerate(records, 1):
        status = t.get("status", "")
        findings_lines.append(
            f"[{t.get('name', '')}] ({status})\n{t.get('summary', '')}"
        )
    findings = "\n\n".join(findings_lines) if findings_lines else "(no findings)"

    # Skip the (extra) synthesis LLM call once the budget is spent — finalize with
    # a plain concatenation instead of spending more tokens to merge.
    _synth_skipped_for_budget = False
    if _budget_on:
        try:
            from app.ai.runner import run_budget as _rbsynth
            if _budget_stopped or _rbsynth.is_exhausted():
                _synth_skipped_for_budget = True
        except Exception:
            _synth_skipped_for_budget = True if _budget_stopped else False

    merged = ""
    if not _synth_skipped_for_budget:
        try:
            question = ""
            try:
                question = str(getattr(rc.get("head_completion", None), "prompt", "") or "")
            except Exception:
                question = ""
            synth_prompt = (
                "You are the lead of a specialist team. Combine your team members' "
                "outputs into ONE coherent, concise brief. Attribute parts to the "
                "member that produced them. If a member errored or is uncertain, say "
                "so rather than inventing content.\n\n"
                + (f"Original request: {question}\n\n" if question else "")
                + f"Team member outputs:\n{findings}\n\n"
                "Combined brief (<= 1500 characters):"
            )
            merged = await _llm_infer(model, synth_prompt)
        except Exception as e:
            logger.debug("run_team_fanout synthesis failed: %s", e)
            merged = ""

    if not merged:
        merged = "\n\n".join(
            [f"- {t.get('name','')}: {t.get('summary','')}" for t in records]
        )

    # One-line budget note when the run was cut short (never a hard crash).
    _budget_note = ""
    if _budget_on and (_budget_stopped or _synth_skipped_for_budget):
        _budget_note = "\n\n_(run stopped at token budget)_"
        out["budget_stopped"] = True

    out["merged_summary"] = ((merged or "")[:_ANSWER_CAP] + _budget_note)
    return out
