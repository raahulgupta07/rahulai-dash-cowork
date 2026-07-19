"""AgentMemoryContextBuilder — surfaces relevant remembered notes (agent memory).

Mirrors DocsContextBuilder. When flags.AGENT_MEMORY is ON, recalls the most
relevant visible memories (own personal + approved shared) for the run's query
+ user + data source and injects them as a "### Remembered notes" block.
Retrieval is QUERY-DRIVEN (vectorless FTS / Jaccard) — no query, no DB hit.
When OFF -> empty section (render() == ""), with no DB hit.

Never raises — degrades to an empty section.
"""
from __future__ import annotations
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.context.sections.agent_memory import (
    AgentMemorySection,
    MemoryItem,
)

# How many top memories to recall/inject.
_TOP_K = 5


class AgentMemoryContextBuilder:
    def __init__(
        self,
        db: AsyncSession,
        organization,
        user=None,
        data_source_ids: Optional[List[str]] = None,
        report=None,
    ):
        self.db = db
        self.organization = organization
        self.user = user
        self.data_source_ids = data_source_ids
        # hybrid Phase 6: the active report — its config carries the Work-mode
        # project_id when the run belongs to a project folder.
        self.report = report

    def _project_id(self) -> Optional[str]:
        """The run's Work-mode project folder id, or None.

        Only consulted when flags.PROJECTS is on. Reads report.config['project_id']
        (set by report_service on Work runs). Never raises.
        """
        try:
            from app.settings.hybrid_flags import flags
            if not flags.PROJECTS:
                return None
            cfg = getattr(self.report, "config", None)
            if isinstance(cfg, dict):
                pid = cfg.get("project_id")
                return str(pid) if pid else None
        except Exception:
            pass
        return None

    async def build(self, query: Optional[str] = None) -> AgentMemorySection:
        # Flag gate: open when Agent Memory is on OR this is a Work run inside a
        # project folder (Phase 6). Empty (no DB hit) when neither applies.
        project_id = self._project_id()
        try:
            from app.settings.hybrid_flags import flags
            mem_on = bool(flags.AGENT_MEMORY)
        except Exception:
            mem_on = False
        if not (mem_on or project_id):
            return AgentMemorySection(items=[])

        # Recall is query-driven — nothing to search without a query.
        if not (query and query.strip()):
            return AgentMemorySection(items=[])

        org_id = str(getattr(self.organization, "id", None) or "")
        if not org_id:
            return AgentMemorySection(items=[])

        user_id = str(getattr(self.user, "id", None) or "") or None
        ds_id = self.data_source_ids[0] if self.data_source_ids else None

        items: List[MemoryItem] = []

        # Phase 6: seed the project's own notes as a pinned memory item so the
        # agent always sees the folder's standing context on a Work run.
        if project_id:
            note = await self._project_notes(project_id)
            if note:
                items.append(MemoryItem(mem_key="project notes", text=note))

        try:
            from app.ai.brain import agent_memory

            rows = await agent_memory.recall(
                self.db,
                organization=self.organization,
                query=query,
                user_id=user_id,
                data_source_id=ds_id,
                project_id=project_id,
                k=_TOP_K,
            )
        except Exception:
            return AgentMemorySection(items=items)

        items.extend(
            MemoryItem(
                mem_key=str((r.get("mem_key") if isinstance(r, dict) else None) or ""),
                text=str((r.get("text") if isinstance(r, dict) else None) or ""),
            )
            for r in (rows or [])
            if isinstance(r, dict)
        )
        return AgentMemorySection(items=items)

    async def _project_notes(self, project_id: str) -> Optional[str]:
        """The project folder's notes text, or None. Never raises."""
        try:
            from sqlalchemy import text as _sql
            row = (
                await self.db.execute(
                    _sql(
                        "SELECT notes FROM projects WHERE id = :pid "
                        "AND deleted_at IS NULL LIMIT 1"
                    ),
                    {"pid": str(project_id)},
                )
            ).fetchone()
            if row and row[0]:
                return str(row[0]).strip()[:1000] or None
        except Exception:
            pass
        return None
