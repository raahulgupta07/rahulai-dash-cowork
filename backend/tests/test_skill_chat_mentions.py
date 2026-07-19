"""P2 deterministic tests for chat-native skill mentions.

Pure-function tests (no DB, no LLM) -> byte-exact, 100% reproducible pass/fail.
Run standalone:  python3 backend/tests/test_skill_chat_mentions.py
Or via pytest:   pytest backend/tests/test_skill_chat_mentions.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ai.skills.chat_mentions import (  # noqa: E402
    extract_skill_mentions,
    strip_skill_mentions,
    SKILL_MENTION_RE,
)

CASES_EXTRACT = [
    # (input, expected names)
    ("", []),
    (None, []),
    ("no tokens here", []),
    ("<$skill:Revenue Waterfall>", ["Revenue Waterfall"]),
    ("run <$skill:Cohort Retention> now", ["Cohort Retention"]),
    ("  <$skill:  Padded Name  > ", ["Padded Name"]),          # trimmed
    ("<$skill:A> then <$skill:B>", ["A", "B"]),                # order preserved
    ("<$skill:Dup> and <$skill:dup>", ["Dup"]),                # case-insensitive dedup
    ("<$skill:With:Colon> ok", ["With:Colon"]),                # colon inside name OK
    ("<$skill:>", []),                                          # empty name ignored
    ("prefix <$skill:X> mid <$skill:Y> <$skill:X> end", ["X", "Y"]),  # dedup across
]

CASES_STRIP = [
    ("", ""),
    (None, None),
    ("no tokens", "no tokens"),
    ("<$skill:Revenue Waterfall>", "Revenue Waterfall"),
    ("run <$skill:Cohort Retention> now", "run Cohort Retention now"),
    ("<$skill:  Padded  >", "Padded"),                          # strips + trims
    ("<$skill:A> and <$skill:B>", "A and B"),
    ("<$skill:With:Colon> ok", "With:Colon ok"),
]


def _run() -> int:
    failures = 0

    for text, expected in CASES_EXTRACT:
        got = extract_skill_mentions(text)
        if got != expected:
            failures += 1
            print(f"FAIL extract({text!r}) -> {got!r} != {expected!r}")

    for text, expected in CASES_STRIP:
        got = strip_skill_mentions(text)
        if got != expected:
            failures += 1
            print(f"FAIL strip({text!r}) -> {got!r} != {expected!r}")

    # Idempotency: stripping twice == stripping once.
    for text, _ in CASES_STRIP:
        once = strip_skill_mentions(text)
        twice = strip_skill_mentions(once)
        if once != twice:
            failures += 1
            print(f"FAIL idempotency({text!r}) {once!r} != {twice!r}")

    # Regex sanity: a token with no closing '>' must NOT match (greedy-safe).
    if SKILL_MENTION_RE.search("<$skill:unterminated"):
        failures += 1
        print("FAIL regex matched an unterminated token")

    total = len(CASES_EXTRACT) + len(CASES_STRIP) + len(CASES_STRIP) + 1
    if failures == 0:
        print(f"PASS all {total} assertions")
        return 0
    print(f"FAILED {failures}/{total}")
    return 1


# pytest entrypoints
def test_extract():
    for text, expected in CASES_EXTRACT:
        assert extract_skill_mentions(text) == expected, text


def test_strip():
    for text, expected in CASES_STRIP:
        assert strip_skill_mentions(text) == expected, text


if __name__ == "__main__":
    sys.exit(_run())
