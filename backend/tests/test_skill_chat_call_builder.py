"""P2 deterministic test for the SkillContextBuilder chat-call force-inject.

Mocks the loader (no DB, no LLM) so the ONLY thing under test is the
force-inject decision: an explicit <$skill:NAME> mention must inline that
skill's body regardless of similarity score, and only when the flag is ON.

Run in-container:
  docker exec ca-app sh -c 'cd /app/backend && PYTHONPATH=/app/backend \
    /opt/venv/bin/python tests/test_skill_chat_call_builder.py'
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app.ai.context.builders.skill_context_builder as scb  # noqa: E402


class _Org:
    id = "org-1"


class _User:
    id = "user-1"


CATALOG = [
    {"id": "s1", "name": "Revenue Waterfall", "description": "bridge revenue by driver"},
    {"id": "s2", "name": "Cohort Retention", "description": "retention by signup cohort"},
]

BODY = {"name": "Cohort Retention", "skill_md": "# Cohort Retention\nStep 1...\n"}


async def _build(query, *, flag_on, body=BODY):
    os.environ["HYBRID_SKILLS_CHAT_CALL"] = "1" if flag_on else "0"

    async def fake_list_visible_skills(*a, **k):
        return list(CATALOG)

    async def fake_get_skill_body(db, *, organization_id, user_id, name):
        # Only returns a body for the exact mentioned name (case-insensitive).
        if body and name.lower() == body["name"].lower():
            return dict(body)
        return None

    async def fake_list_studio_pinned(*a, **k):
        return []

    scb.list_visible_skills = fake_list_visible_skills
    scb.get_skill_body = fake_get_skill_body
    scb.list_studio_pinned_skill_ids = fake_list_studio_pinned

    builder = scb.SkillContextBuilder(db=None, organization=_Org(), user=_User())
    return await builder.build(query=query)


async def _main() -> int:
    failures = 0

    # 1. Flag ON + mention -> force-inject the mentioned skill's body,
    #    even though "Revenue" ranks higher for this query text.
    sec = await _build("show revenue but use <$skill:Cohort Retention>", flag_on=True)
    if sec.injected_body != BODY["skill_md"]:
        failures += 1
        print(f"FAIL(1) injected_body={sec.injected_body!r}")
    if sec.injected_name != "Cohort Retention":
        failures += 1
        print(f"FAIL(1) injected_name={sec.injected_name!r}")
    # catalog still emitted for the rest
    if not sec.items:
        failures += 1
        print("FAIL(1) catalog empty, expected L1 items present")

    # 2. Flag OFF -> mention ignored, no forced body.
    sec = await _build("use <$skill:Cohort Retention>", flag_on=False)
    if sec.injected_body is not None:
        failures += 1
        print(f"FAIL(2) injected_body should be None, got {sec.injected_body!r}")

    # 3. Flag ON, mention present, but loader returns no body -> graceful None.
    sec = await _build("use <$skill:Nonexistent>", flag_on=True)
    if sec.injected_body is not None:
        failures += 1
        print(f"FAIL(3) injected_body should be None, got {sec.injected_body!r}")

    # 4. Flag ON, no mention -> no forced body (ranking/autoinject path only).
    sec = await _build("just show revenue", flag_on=True)
    if sec.injected_body is not None:
        failures += 1
        print(f"FAIL(4) injected_body should be None (no mention), got {sec.injected_body!r}")

    if failures == 0:
        print("PASS all 4 builder scenarios")
        return 0
    print(f"FAILED {failures}")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(_main()))
