"""Seed the bundled default-skill library into the DB on startup (idempotent).

Ships the curated ``skills_library/`` (our analytics skills + the MiniMax
document skills: minimax-xlsx / pptx-generator / minimax-pdf / minimax-docx) as
``scope='global'``, ``status='active'`` so a fresh install has a working skill
catalog out of the box — no manual install click.

Idempotent: the importer upserts by ``(organization_id, name)`` and re-imports
the SKILL.md body + files, so running this every boot just refreshes. Gated on
``HYBRID_DEFAULT_SKILLS`` (default ON). Fail-soft — never blocks boot.

NOTE: this only INSTALLS the catalog rows. Whether the agent auto-picks a skill
is governed by ``HYBRID_SKILLS`` (read/catalog) and script execution by the
separate ``HYBRID_SKILL_EXEC`` (kept OFF by default — livelock risk). A skill's
SKILL.md guidance still helps the agent even with exec off, because the agent
writes its own code through the normal create_data / sandbox path.
"""
from __future__ import annotations

import logging
import os
from typing import List

logger = logging.getLogger(__name__)


def _skills_library_dir() -> str | None:
    """Locate the bundled skills_library dir (repo root, one level above backend)."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.abspath(os.path.join(here, "..", "..", "..", "..", "skills_library")),  # /app/skills_library
        os.path.abspath(os.path.join(here, "..", "..", "..", "skills_library")),
        "/app/skills_library",
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return None


async def seed_default_skills(db) -> int:
    """Import every skills_library/*/SKILL.md folder into every org as a global,
    active skill. Returns the number of skill rows seeded/updated. Fail-soft."""
    try:
        from app.settings.hybrid_flags import flags
        if not getattr(flags, "DEFAULT_SKILLS", False):
            return 0
    except Exception:
        return 0

    base = _skills_library_dir()
    if not base:
        logger.info("seed_default_skills: no skills_library dir found; skipping")
        return 0

    try:
        folders: List[str] = [
            d for d in sorted(os.listdir(base))
            if os.path.isfile(os.path.join(base, d, "SKILL.md"))
        ]
    except Exception as e:  # noqa: BLE001
        logger.warning("seed_default_skills: cannot list %s: %s", base, e)
        return 0

    if not folders:
        return 0

    from sqlalchemy import select
    from app.models.organization import Organization
    from app.ai.skills.importer import import_skill_folder

    try:
        orgs = (await db.execute(select(Organization))).scalars().all()
    except Exception as e:  # noqa: BLE001
        logger.warning("seed_default_skills: cannot load orgs: %s", e)
        return 0

    if not orgs:
        return 0

    seeded = 0
    for org in orgs:
        for folder in folders:
            root = os.path.join(base, folder)
            try:
                await import_skill_folder(
                    db,
                    organization_id=str(org.id),
                    owner_user_id=None,
                    root_dir=root,
                    scope="global",
                    status="active",
                    category="library",
                )
                seeded += 1
            except Exception as e:  # noqa: BLE001 — one bad skill never blocks the rest
                logger.warning("seed_default_skills: %s failed: %s", folder, e)

    logger.info(
        "seed_default_skills: seeded/updated %d skill rows (%d skills × %d orgs)",
        seeded, len(folders), len(orgs),
    )
    return seeded
