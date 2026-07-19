"""Grounding reconcile — stop STALE learned rows from advertising dead tables.

When a connector's underlying schema shifts (e.g. a Power BI dataset re-pointed
from a project-having model to a retail-only one), the freshly-synced tables are
correct but the OLD learned knowledge is not: published instructions that talk
about "@projects / @subjects" and metrics whose ``table_ref`` points at a table
that no longer exists keep getting injected → the agent confidently offers an
analysis that dead-ends ("project tracking tables aren't available").

This module reconciles learned rows against the data source's LIVE (active)
tables:
- **Metrics** (structured ``table_ref``) — precise, safe to auto-act: a metric
  whose table is gone is HELD (``status='draft'`` so it stops injecting; never
  hard-deleted).
- **Instructions** (freeform, may be mixed-domain) — conservative: only a
  *pure-dead* row (every table it references is gone AND it references at least
  one) is auto-demoted published→draft; a mixed row is just flagged.

Everything is gated on ``flags.GROUNDING_RECONCILE`` by the callers and is
fail-soft (a read that can't see the schema returns an EMPTY live set → we hold
NOTHING, never a false positive). Never raises.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Table-name extraction                                                       #
# --------------------------------------------------------------------------- #

# `@table` mentions.
_AT_RE = re.compile(r"@(\w+)")
# a word immediately before a `[column]` bracket. Measures are `[Measure]` with
# NO word before the bracket, so `\w+\[` naturally skips them.
_BRACKET_RE = re.compile(r"(\w+)\s*\[")
# `dataset/table` slashed names.
_SLASH_RE = re.compile(r"\b(\w+/\w+)\b")


def _table_candidates(name: Any) -> Set[str]:
    """Lowercased forms a table name can match on: the full ``dataset/table``
    AND the leaf ``table``. Pure, never raises."""
    t = str(name or "").strip().lower()
    if not t:
        return set()
    out = {t}
    if "/" in t:
        out.add(t.rsplit("/", 1)[-1])
    return out


def _referenced_tables(text: Any) -> Set[str]:
    """Extract INTENTIONAL table references from freeform instruction text
    (lowercased) — the ``@table`` sigil only.

    Freeform instruction prose is full of ``word/word`` phrases ("brand/shop",
    "level/status") and ``word[…]`` fragments ("table[column]", "the exact table")
    that are NOT table names — extracting those produced false "missing table"
    flags on perfectly valid retail instructions. Our learned instructions name
    real tables with the explicit ``@Name`` convention (e.g. ``@projects``,
    ``@CityRewards_Transactions``), so we key off that alone. Metrics are matched
    separately via their structured ``table_ref`` (no text heuristics needed).

    Never raises → empty set on any error.
    """
    out: Set[str] = set()
    try:
        for m in _AT_RE.findall(str(text or "")):
            out.add(m.lower())
    except Exception:  # noqa: BLE001
        return set()
    return out


async def _live_table_names(db: AsyncSession, data_source: Any) -> Set[str]:
    """Lowercased set of the data source's REAL table names that still EXIST —
    both the full ``dataset/table`` and the leaf ``table`` form.

    Uses ``include_inactive=True``: the question is whether a table still EXISTS
    in the schema, not whether it is currently active. A deactivated-but-present
    table (e.g. a staging table) is still a valid reference target and must not be
    reported as missing/dead.

    Fail-soft: an empty set means "schema couldn't be read → do nothing" (we must
    NEVER hold rows on an unknown schema — that would be a false positive).
    """
    live: Set[str] = set()
    try:
        tables = await data_source.get_schemas(db, include_inactive=True)
        for t in tables or []:
            live |= _table_candidates(getattr(t, "name", None))
    except Exception as e:  # noqa: BLE001
        logger.debug("grounding_reconcile: live schema read failed for %s: %s",
                     getattr(data_source, "id", "?"), e)
        return set()
    return live


async def live_table_names_for_sources(
    db: AsyncSession, data_source_ids: List[str]
) -> Set[str]:
    """Union of live table names across several data sources (for inject-time
    hooks that hold only ``data_source_ids``). Fail-soft → empty set."""
    live: Set[str] = set()
    try:
        from app.models.data_source import DataSource
        ids = [str(x) for x in (data_source_ids or []) if x]
        if not ids:
            return set()
        rows = (await db.execute(
            select(DataSource).where(DataSource.id.in_(ids))
        )).scalars().all()
        for ds in rows:
            live |= await _live_table_names(db, ds)
    except Exception:  # noqa: BLE001
        return set()
    return live


def table_ref_is_live(table_ref: Any, live: Set[str]) -> bool:
    """True when a metric's ``table_ref`` (full or leaf) is in the live set.

    A blank ``table_ref`` is treated as live (nothing to reconcile). An empty
    ``live`` set (unknown schema) is also treated as live — never drop on unknown.
    A SENTINEL ``table_ref`` that is not a real table — e.g. ``#Measure`` for a
    Power BI model measure (no backing table) — is also treated as live: a
    measure-based metric is not bound to a table, so table-existence can't judge
    it (otherwise every measure metric would be wrongly held).
    """
    raw = str(table_ref or "").strip()
    if raw.startswith("#"):
        return True
    cands = _table_candidates(table_ref)
    if not cands or not live:
        return True
    return not cands.isdisjoint(live)


# --------------------------------------------------------------------------- #
# Reconcile                                                                    #
# --------------------------------------------------------------------------- #

async def reconcile_data_source(
    db: AsyncSession, data_source: Any, *, apply: bool = False
) -> Dict[str, Any]:
    """Reconcile a data source's learned metrics + instructions against its live
    (active) tables.

    Returns ``{"findings": [...], "held_metrics": n, "flagged_instructions": n}``.
    Dry-run by default; ``apply=True`` HOLDS dead metrics (status→'draft') and
    auto-demotes pure-dead published instructions (status→'draft'). Never raises;
    each row is wrapped in try/except.
    """
    findings: List[Dict[str, Any]] = []
    held_metrics = 0
    flagged_instructions = 0

    live = await _live_table_names(db, data_source)
    # Unknown schema → do nothing (never a false positive).
    if not live:
        return {"findings": findings, "held_metrics": 0, "flagged_instructions": 0}

    ds_id = str(getattr(data_source, "id", ""))
    changed = False

    # --- METRICS (precise, safe to auto-hold) ------------------------------- #
    try:
        from app.models.metric_definition import MetricDefinition
        metrics = (await db.execute(
            select(MetricDefinition).where(
                MetricDefinition.data_source_id == ds_id,
                MetricDefinition.deleted_at.is_(None),
            )
        )).scalars().all()
    except Exception:  # noqa: BLE001
        metrics = []

    for m in metrics:
        try:
            ref = (getattr(m, "table_ref", "") or "").strip()
            if not ref:
                continue
            if table_ref_is_live(ref, live):
                continue
            findings.append({
                "kind": "metric",
                "id": str(m.id),
                "name": m.name,
                "missing_tables": [ref],
                "action": "hold",
            })
            held_metrics += 1
            if apply and getattr(m, "status", None) != "draft":
                m.status = "draft"
                try:
                    from app.ai.brain.knowledge_proposer import attach_evidence
                    attach_evidence(m, f"table not in live schema: {ref}")
                except Exception:  # noqa: BLE001
                    pass
                changed = True
        except Exception as e:  # noqa: BLE001 — per-row fail-soft
            logger.debug("grounding_reconcile: metric %s failed: %s",
                         getattr(m, "id", "?"), e)

    # --- INSTRUCTIONS (conservative — freeform, may be mixed-domain) -------- #
    try:
        from app.models.instruction import (
            Instruction,
            instruction_data_source_association,
        )
        inst_rows = (await db.execute(
            select(Instruction).where(
                Instruction.deleted_at.is_(None),
                Instruction.id.in_(
                    select(instruction_data_source_association.c.instruction_id).where(
                        instruction_data_source_association.c.data_source_id == ds_id
                    )
                ),
            )
        )).scalars().all()
    except Exception:  # noqa: BLE001
        inst_rows = []

    for inst in inst_rows:
        try:
            refs = _referenced_tables(getattr(inst, "text", "") or "")
            if not refs:
                continue
            missing = refs - live
            if not missing:
                continue
            pure_dead = missing == refs  # every referenced table is gone
            action = "flag"
            if apply and pure_dead and getattr(inst, "status", None) == "published":
                inst.status = "draft"
                action = "demote"
                changed = True
            # attach_evidence is a no-op when the row has no list JSON col.
            try:
                from app.ai.brain.knowledge_proposer import attach_evidence
                attach_evidence(
                    inst,
                    "references missing table(s): " + ", ".join(sorted(missing)),
                )
                if action == "flag":
                    changed = True
            except Exception:  # noqa: BLE001
                pass
            findings.append({
                "kind": "instruction",
                "id": str(inst.id),
                "name": (getattr(inst, "title", None) or (getattr(inst, "text", "") or "")[:60]),
                "missing_tables": sorted(missing),
                "action": action,
            })
            flagged_instructions += 1
        except Exception as e:  # noqa: BLE001 — per-row fail-soft
            logger.debug("grounding_reconcile: instruction %s failed: %s",
                         getattr(inst, "id", "?"), e)

    if apply and changed:
        try:
            await db.commit()
        except Exception:  # noqa: BLE001
            try:
                await db.rollback()
            except Exception:  # noqa: BLE001
                pass

    return {
        "findings": findings,
        "held_metrics": held_metrics,
        "flagged_instructions": flagged_instructions,
    }
