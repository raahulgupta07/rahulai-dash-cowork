"""Chat-native skill mentions (P2, HYBRID_SKILLS_CHAT_CALL).

OpenWebUI-style progressive disclosure, user-driven. The user picks a skill in
the prompt box; the frontend inserts a machine token ``<$skill:NAME>``. The
backend then:

  1. detects the token in the run query (``extract_skill_mentions``) and
     force-injects that skill's full SKILL.md body — bypassing the similarity
     ranking / auto-inject floor (the user asked for it explicitly), and
  2. strips the token before the model sees it (``strip_skill_mentions``) so the
     prompt reads as clean text, never raw markup.

Pure functions, no I/O, never raise -> unit-testable to exact strings. This
mirrors OpenWebUI's ``SKILL_MENTION_RE`` / ``strip_skill_mentions`` pair
(middleware.py) adapted to our ``<$skill:NAME>`` token and name-keyed loader.
"""
from __future__ import annotations

import re
from typing import List

# Token the frontend emits when a user selects a skill in the prompt box:
#   <$skill:Revenue Waterfall>
# NAME is the skill's display name (may contain spaces / punctuation); the first
# '>' terminates it. Names never legitimately contain '>' so this is unambiguous.
SKILL_MENTION_RE = re.compile(r"<\$skill:([^>]+)>")


def extract_skill_mentions(text: str) -> List[str]:
    """Skill names mentioned in ``text``, order-preserved and de-duplicated.

    Returns ``[]`` for ``None`` / empty / no-match. Names are whitespace-trimmed;
    de-dup is case-insensitive but the first-seen casing is preserved (the loader
    resolves names case-insensitively).
    """
    if not text:
        return []
    seen: set = set()
    out: List[str] = []
    for m in SKILL_MENTION_RE.finditer(text):
        name = (m.group(1) or "").strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            out.append(name)
    return out


def strip_skill_mentions(text: str) -> str:
    """Replace each ``<$skill:NAME>`` token with the bare ``NAME``.

    So the model sees readable text, never raw markup. Idempotent and safe on
    token-free text (returns it unchanged).
    """
    if not text:
        return text
    return SKILL_MENTION_RE.sub(lambda m: (m.group(1) or "").strip(), text)
