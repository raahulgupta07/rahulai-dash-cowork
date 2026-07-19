"""Deterministic test: skill READ vs EXEC flag split (livelock decouple).

Proves run_skill_file (sandbox exec) is gated separately from the safe skill
READ tools, so SKILLS can be ON for catalog/load/chat-call WITHOUT exposing the
livelock-prone exec loop.

Run in-container:
  docker exec ca-app sh -c 'cd /app/backend && PYTHONPATH=/app/backend \
    /opt/venv/bin/python tests/test_skill_exec_split.py'
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def _catalog_names(skills, exec_):
    os.environ["HYBRID_SKILLS"] = "1" if skills else "0"
    os.environ["HYBRID_SKILL_EXEC"] = "1" if exec_ else "0"
    # Fresh registry each config; get_catalog reads flags live (env-backed).
    from app.ai.registry import ToolRegistry

    reg = ToolRegistry()
    names = set()
    for pt in ("both", "research", "action"):
        for t in reg.get_catalog_for_plan_type(pt):
            names.add(t["name"])
    return names


def _main() -> int:
    failures = 0

    # A. SKILLS on, EXEC off -> READ tools present, run_skill_file ABSENT.
    n = _catalog_names(skills=True, exec_=False)
    if "load_skill" not in n:
        failures += 1; print("FAIL(A) load_skill missing when SKILLS on")
    if "read_skill_file" not in n:
        failures += 1; print("FAIL(A) read_skill_file missing when SKILLS on")
    if "run_skill_file" in n:
        failures += 1; print("FAIL(A) run_skill_file present with EXEC off (livelock exposure)")

    # B. SKILLS on, EXEC on -> all three present.
    n = _catalog_names(skills=True, exec_=True)
    for t in ("load_skill", "read_skill_file", "run_skill_file"):
        if t not in n:
            failures += 1; print(f"FAIL(B) {t} missing when SKILLS+EXEC on")

    # C. SKILLS off -> none of the skill tools present (regardless of EXEC).
    n = _catalog_names(skills=False, exec_=True)
    for t in ("load_skill", "read_skill_file", "run_skill_file"):
        if t in n:
            failures += 1; print(f"FAIL(C) {t} present when SKILLS off")

    if failures == 0:
        print("PASS skill READ/EXEC split: A(read-only) B(full) C(off) all correct")
        return 0
    print(f"FAILED {failures}")
    return 1


if __name__ == "__main__":
    sys.exit(_main())
