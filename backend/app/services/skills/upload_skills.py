"""Load-time skill execution (flag ``HYBRID_UPLOAD_SKILLS``).

Runs the analysis skills tagged ``when: on_upload`` in their SKILL.md frontmatter
(data-quality-audit, schema-mapper, semantic-model-builder, data-catalog-entry)
as a fail-soft TRAIN stage against freshly-profiled data. Outputs land as PENDING
suggestions via the existing knowledge-proposer / approval gate — never auto-commit.

Phase 1: skeleton only (selector + no-op runner). Phase 2 fills in execution.
Phase 3 wires ``run_upload_skills`` into ``train_orchestrator`` as a stage.

Discipline (mirrors the rest of the repo):
  * fail-soft — never raises into the train loop; every error is caught + logged.
  * flag-gated — no-op unless ``flags.UPLOAD_SKILLS``.
  * scope — per-org, per-data-source; PII-aware; one org's data never leaks.
  * propose, never impose — outputs are pending, approved by a human.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("app.services.skills.upload_skills")

# Skills whose frontmatter carries `when: on_upload` — the load-time set. The
# selector below reads the tag from each skill's markdown; this list is the
# expected/curated set for a fast-path + a sanity check.
ON_UPLOAD_SKILLS = (
    "data-quality-audit",
    "schema-mapper",
    "semantic-model-builder",
    "data-catalog-entry",
)


def _has_on_upload_tag(skill_md: str) -> bool:
    """True when the SKILL.md frontmatter declares ``when: on_upload``.

    Only inspects the leading frontmatter block (between the first two ``---``)
    so a mention deeper in the body can't false-positive.
    """
    if not skill_md:
        return False
    text = skill_md.lstrip()
    if not text.startswith("---"):
        return False
    end = text.find("---", 3)
    front = text[3:end] if end != -1 else text[3:400]
    for line in front.splitlines():
        s = line.strip().lower()
        if s.startswith("when:") and "on_upload" in s:
            return True
    return False


async def select_upload_skills(
    db: Any, *, organization_id: str
) -> List[Dict[str, Any]]:
    """Return the active org skills tagged ``when: on_upload``.

    Fail-soft: any error → empty list (the train stage then no-ops).
    """
    try:
        from sqlalchemy import text as _text

        rows = (
            await db.execute(
                _text(
                    "select name, description, skill_md from skills "
                    "where organization_id = :o and status = 'active'"
                ),
                {"o": organization_id},
            )
        ).all()
    except Exception as e:  # noqa: BLE001 - fail-soft
        logger.warning("select_upload_skills query failed: %s", e)
        return []

    selected: List[Dict[str, Any]] = []
    for name, description, skill_md in rows:
        if _has_on_upload_tag(skill_md or ""):
            selected.append(
                {"name": name, "description": description or "", "skill_md": skill_md or ""}
            )
    return selected


# Bounds — keep the load-time pass cheap + fail-soft.
_MAX_TABLES = 8
_MAX_COLS = 40
_MAX_EXAMPLES = 4
_MAX_OUTPUT_CHARS = 6000


def _fmt_columns(cols: Any) -> List[str]:
    """Render a table's profiled columns as compact ``name (dtype) [role] …`` lines."""
    lines: List[str] = []
    if not isinstance(cols, list):
        return lines
    for c in cols[:_MAX_COLS]:
        if not isinstance(c, dict):
            continue
        name = c.get("name") or c.get("column") or ""
        if not name:
            continue
        dtype = c.get("dtype") or c.get("type") or ""
        meta = c.get("metadata") if isinstance(c.get("metadata"), dict) else {}
        role = meta.get("role") or c.get("role") or ""
        vals = meta.get("values") or c.get("values") or []
        null_pct = meta.get("null_pct")
        distinct = meta.get("distinct") or meta.get("cardinality")
        parts = [f"{name}"]
        if dtype:
            parts.append(f"({dtype})")
        if role:
            parts.append(f"[{role}]")
        if isinstance(vals, list) and vals:
            ex = ", ".join(str(v) for v in vals[:_MAX_EXAMPLES])
            parts.append(f"e.g. {ex}")
        if null_pct not in (None, ""):
            parts.append(f"nulls~{null_pct}")
        if distinct not in (None, ""):
            parts.append(f"distinct~{distinct}")
        lines.append("  - " + " ".join(parts))
    return lines


async def build_schema_digest(db: Any, *, data_source_id: str) -> str:
    """Compact profiled-schema text the load-time skills reason over.

    Reads the active ``datasource_tables`` (name, no_rows, columns JSON w/ profiler
    metadata, pks/fks) and formats a short digest. Fail-soft: '' on any error.
    """
    try:
        from sqlalchemy import text as _text

        rows = (
            await db.execute(
                _text(
                    "select name, no_rows, columns, pks, fks from datasource_tables "
                    "where datasource_id = :d and coalesce(is_active, true) = true "
                    "and deleted_at is null order by coalesce(no_rows,0) desc limit :n"
                ),
                {"d": data_source_id, "n": _MAX_TABLES},
            )
        ).all()
    except Exception as e:  # noqa: BLE001 - fail-soft
        logger.warning("build_schema_digest failed: %s", e)
        return ""

    blocks: List[str] = []
    for name, no_rows, cols, pks, fks in rows:
        head = f"TABLE {name}"
        if no_rows:
            head += f" ({no_rows:,} rows)"
        lines = [head]
        if pks:
            lines.append(f"  primary key: {pks}")
        if fks:
            lines.append(f"  foreign keys: {fks}")
        lines.extend(_fmt_columns(cols))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


_MAX_DOC_CHARS = 12000


async def build_doc_digest(db: Any, *, data_source_id: str) -> str:
    """Compact text of the data source's ingested ATTACHMENTS (pptx/docx/xlsx/pdf).

    The attachment-analyze / semantic skills read this to pull definitions, business
    rules, and metric logic out of the documents a user attached to the agent. Reads
    approved ``knowledge_docs`` for the ds (title + body). Fail-soft: '' on error.
    """
    try:
        from sqlalchemy import text as _text

        rows = (
            await db.execute(
                _text(
                    "select title, body from knowledge_docs "
                    "where data_source_id = :d and status = 'approved' "
                    "and coalesce(body,'') <> '' order by length(body) desc limit 6"
                ),
                {"d": data_source_id},
            )
        ).all()
    except Exception as e:  # noqa: BLE001 - fail-soft
        logger.warning("build_doc_digest failed: %s", e)
        return ""

    parts: List[str] = []
    budget = _MAX_DOC_CHARS
    for title, body in rows:
        if budget <= 0:
            break
        chunk = (body or "")[: min(4000, budget)]
        parts.append(f"DOCUMENT: {title}\n{chunk}")
        budget -= len(chunk)
    return "\n\n".join(parts)


def _build_skill_prompt(skill_md: str, schema_digest: str, doc_digest: str = "") -> str:
    """Prompt = the skill's playbook + the profiled schema + attached-doc text.

    Data-shaped skills use the schema; attachment-analyze / semantic skills use the
    documents. Every skill gets both and uses what its method needs.
    """
    doc_block = (
        f"\n=== ATTACHED DOCUMENTS (from the agent's uploaded files) ===\n{doc_digest}\n"
        if doc_digest else ""
    )
    return (
        "You are running an analytics skill at DATA-LOADING time, before any user "
        "question. Apply the skill's method below to the data and documents described, "
        "and produce ONLY the skill's stated output — grounded strictly in what is "
        "given, never inventing tables, columns, numbers, or definitions. Be concise.\n\n"
        "=== SKILL ===\n"
        f"{skill_md}\n\n"
        "=== DATA (freshly profiled schema) ===\n"
        f"{schema_digest}\n"
        f"{doc_block}\n"
        "=== YOUR OUTPUT ===\n"
        "Follow the skill's 'Output shape' exactly. If the inputs lack what the skill "
        "needs, say so briefly rather than guessing."
    )


def _make_infer(model: Any, scope: str):
    """Lazy sync LLM inference, same shape as the knowledge-proposer/train callers."""
    def infer(p: str) -> str:
        from app.ai.llm.llm import LLM
        from app.dependencies import async_session_maker

        return LLM(model, usage_session_maker=async_session_maker).inference(
            p, usage_scope=scope
        )

    return infer


_TITLES = {
    "data-quality-audit": "Data quality audit (auto, on upload)",
    "schema-mapper": "Schema map & joins (auto, on upload)",
    "semantic-model-builder": "Proposed metrics & dimensions (auto, on upload)",
    "data-catalog-entry": "Data catalog (auto, on upload)",
}


async def _persist_pending(
    db: Any, *, organization_id: str, data_source_id: str, skill_name: str, output: str
) -> Optional[str]:
    """Persist one skill output as a PENDING instruction scoped to this data source.

    Works on STRING ids only — no ORM attribute access — so it is safe in the
    connector-train flow where the org/data_source ORM objects have been expired by
    prior commits (touching ``organization.id`` there fires a sync lazy load →
    MissingGreenlet). Scope-links via a direct insert into the association table so a
    load-time insight is NEVER treated as an org-global instruction (the known
    cross-agent leak). Status ``pending`` → Review only; the agent can't see it until
    approved. Fail-soft: returns the new id, or None on any error.
    """
    try:
        from app.models.instruction import Instruction

        title = _TITLES.get(skill_name, f"{skill_name} (auto, on upload)")
        inst = Instruction(
            text=output,
            title=title,
            source_type="ai",
            status="pending",          # review gate — not published, agent can't see it
            load_mode="auto",
            category="data_insight",
            ai_source=f"upload_skill:{skill_name}",
            organization_id=organization_id,
        )
        db.add(inst)
        await db.flush()
        inst_id = str(getattr(inst, "id", None) or "")
        # SCOPE LINK — must run or this becomes an org-global instruction (leak).
        # Insert straight into the association table: `Instruction.data_sources` is
        # lazy='raise', so assigning the relationship fires a forbidden lazy load.
        from sqlalchemy import text as _text
        await db.execute(
            _text(
                "insert into instruction_data_source_association "
                "(instruction_id, data_source_id) values (:i, :d) "
                "on conflict do nothing"
            ),
            {"i": inst_id, "d": data_source_id},
        )
        await db.flush()
        return inst_id
    except Exception as e:  # noqa: BLE001 - fail-soft, one failure never sinks the run
        logger.warning("_persist_pending(%s) failed: %s", skill_name, e)
        return None


async def run_upload_skills(
    db: Any,
    *,
    organization_id: Optional[str] = None,
    data_source_id: Optional[str] = None,
    organization: Any = None,
    data_source: Any = None,
    model: Optional[Any] = None,
    user: Optional[Any] = None,
    llm_inference: Optional[Any] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Execute the ``on_upload`` skills against the freshly-profiled data source.

    Prefer the STRING ``organization_id`` / ``data_source_id`` args — the whole hot
    path is string-only so it is safe in the connector-train flow where the ORM
    objects have been expired by prior commits (a ``.id`` access there fires a sync
    lazy load → MissingGreenlet). The ORM object kwargs are a fallback only.

    Runs each tagged skill via the LLM grounded in the profiled schema, and (when
    ``persist``) writes each output as a PENDING, data-source-scoped instruction so
    it shows up in Review for human approval — never auto-committed, never visible
    to the agent until approved. Never raises.
    """
    from app.settings.hybrid_flags import flags

    if not getattr(flags, "UPLOAD_SKILLS", False):
        return {"skipped": "flag off"}

    org_id = organization_id or (str(getattr(organization, "id", "")) if organization is not None else "")
    ds_id = data_source_id or (str(getattr(data_source, "id", "")) if data_source is not None else "")
    if not org_id or not ds_id:
        return {"skipped": "no org/ds"}

    # Run all DB work in our OWN fresh session (the _route_inbox / distiller pattern):
    # the caller's train session may be mid-transaction or dirty-after-rollback when
    # this stage fires, which would make our SELECTs fail-soft to empty. An isolated
    # session also means our commit never disturbs the train loop's own writes.
    from app.settings.database import create_async_session_factory
    _Session = create_async_session_factory()

    async with _Session() as db:  # shadow: everything below uses the fresh session
        try:
            skills = await select_upload_skills(db, organization_id=org_id)
        except Exception as e:  # noqa: BLE001 - fail-soft
            logger.warning("run_upload_skills selection failed: %s", e)
            return {"error": f"select: {e}"}
        if not skills:
            return {"selected": [], "count": 0, "executed": 0, "results": []}

        digest = await build_schema_digest(db, data_source_id=ds_id)
        doc_digest = await build_doc_digest(db, data_source_id=ds_id)
        if not digest and not doc_digest:
            return {"selected": [s["name"] for s in skills], "count": len(skills),
                    "executed": 0, "results": [], "note": "no profiled schema or docs yet"}

        infer = llm_inference or _make_infer(model, "upload_skill")

        results: List[Dict[str, Any]] = []
        pending_ids: List[str] = []
        for sk in skills:
            name = sk["name"]
            try:
                prompt = _build_skill_prompt(sk["skill_md"], digest, doc_digest)
                raw = (infer(prompt) or "").strip()
                if len(raw) > _MAX_OUTPUT_CHARS:
                    raw = raw[:_MAX_OUTPUT_CHARS] + " …[truncated]"
                pid = None
                if raw and persist:
                    pid = await _persist_pending(
                        db, organization_id=org_id, data_source_id=ds_id,
                        skill_name=name, output=raw,
                    )
                    if pid:
                        pending_ids.append(pid)
                results.append({"skill": name, "ok": bool(raw), "output": raw,
                                "pending_id": pid, "error": None})
                logger.info("upload_skill ran: %s (%d chars, pending=%s)", name, len(raw), pid)
            except Exception as e:  # noqa: BLE001 - one skill failing never sinks the rest
                results.append({"skill": name, "ok": False, "output": "", "error": str(e)[:160]})
                logger.warning("upload_skill %s failed: %s", name, e)

        if persist and pending_ids:
            try:
                await db.commit()
            except Exception as e:  # noqa: BLE001 - fail-soft
                logger.warning("run_upload_skills commit failed: %s", e)
                try:
                    await db.rollback()
                except Exception:
                    pass

        return {
            "selected": [s["name"] for s in skills],
            "count": len(skills),
            "executed": sum(1 for r in results if r["ok"]),
            "pending_created": len(pending_ids),
            "pending_ids": pending_ids,
            "results": results,
        }
