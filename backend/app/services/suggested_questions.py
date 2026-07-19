"""Selection-driven suggested questions (HYBRID_SUGGESTED_QUESTIONS).

Given the connector(s)/plugin(s)/folder(s) the user currently has selected, ask
the org's default LLM (OpenRouter) for 4 buckets of ready-to-send questions —
build / analyze / brief / automate — grounded in the real tables + trained
starters of those exact sources. Cached per selection so re-opening the same
picker doesn't re-pay the LLM. Fail-soft: any error → deterministic fallback
built from the sources' own starters, never blank, never raises.
"""
from __future__ import annotations

import asyncio
import json
import re
import time

from sqlalchemy import select

from app.ai.llm import LLM
from app.dependencies import async_session_maker
from app.models.data_source import DataSource
from app.models.llm_model import LLMModel

_BUCKETS = ("build", "analyze", "brief", "automate")
_CACHE: dict[str, tuple[float, dict]] = {}
_TTL = 3600.0  # 1h — schema/starters rarely change within a session
_MAX_SOURCES = 3
_SCHEMA_CHARS = 1500


def _empty() -> dict:
    return {k: [] for k in _BUCKETS}


def _clean_name(raw: str | None) -> str:
    n = str(raw or "").split("·")[0]
    n = re.sub(r"\(user\s*sign-?in\)", "", n, flags=re.I).strip()
    return n or "this data"


def _starters(ds: DataSource) -> list[str]:
    out: list[str] = []
    for s in (ds.conversation_starters or []):
        s = str(s or "")
        # stored as "Title\nPrompt" — take the prompt (or the whole line)
        line = s.split("\n", 1)[-1].strip() if "\n" in s else s.strip()
        if line:
            out.append(line)
    return out[:6]


def _fallback(sources: list[DataSource]) -> dict:
    """No-LLM deterministic set from the sources' own starters + name."""
    name = _clean_name(sources[0].name) if sources else "this data"
    starters: list[str] = []
    for ds in sources:
        starters.extend(_starters(ds))
    analyze = starters[:4] or [
        f"Summarize {name}: row count, date range and key dimensions",
        "Show the main metrics and how they trend over time",
        "What stands out or looks unusual in this data?",
        "Break down the primary measure by its top category",
    ]
    return {
        "build": [
            f"Build a dashboard for {name}",
            f"Build a board deck of {name} highlights",
            "Build a KPI dashboard from this data",
            "Build a report on the top results",
        ],
        "analyze": analyze,
        "brief": [
            f"Brief me on recent work in {name}",
            "Brief me on the key metrics",
            "Brief me on what changed recently",
            "Brief me on anything unusual",
        ],
        "automate": [
            f"Automate a weekly {name} summary",
            "Automate a daily KPI digest",
            "Automate an alert when the metrics move",
            "Automate a monthly deck",
        ],
    }


def _coerce(raw: str, sources: list[DataSource]) -> dict:
    txt = (raw or "").strip()
    txt = re.sub(r"^```(?:json)?|```$", "", txt.strip(), flags=re.I).strip()
    try:
        data = json.loads(txt, strict=False)
    except Exception:
        return _fallback(sources)
    if not isinstance(data, dict):
        return _fallback(sources)
    out = _empty()
    for k in _BUCKETS:
        vals = data.get(k) or []
        if isinstance(vals, str):
            vals = [vals]
        out[k] = [str(v).strip() for v in vals if str(v).strip()][:5]
    # If the model returned nothing usable, fall back so it's never blank.
    if not any(out[k] for k in _BUCKETS):
        return _fallback(sources)
    # Backfill empty buckets from the deterministic set.
    fb = _fallback(sources)
    for k in _BUCKETS:
        if not out[k]:
            out[k] = fb[k]
    return out


async def _resolve_model(db, organization):
    """Prefer the org's SMALL/fast model (gemini-flash-lite class) — suggestions
    don't need the heavy analysis model, and it's ~10x faster + cheaper. Fall back
    to the org default."""
    try:
        r = await db.execute(
            select(LLMModel).filter(
                LLMModel.organization_id == organization.id,
                LLMModel.is_small_default == True,  # noqa: E712
                LLMModel.is_enabled == True,  # noqa: E712
            )
        )
        m = r.scalars().first()
        if m:
            return m
    except Exception:
        pass
    return await organization.get_default_llm_model(db)


def _build_prompt(blocks: list[str]) -> str:
    joined = "\n\n".join(blocks)
    return f"""You suggest ready-to-send analytics questions for a data app.

The user has these data sources selected:

{joined}

Produce a strict JSON object with EXACTLY these keys: "build", "analyze", "brief", "automate".
Each key maps to an array of 4 short, specific, ready-to-send questions or tasks the user could click to run RIGHT NOW.

Category meaning:
- build   → make a dashboard, deck, or report from this data
- analyze → deep data questions (rankings, breakdowns, trends, comparisons, root causes)
- brief   → summaries, recent work, key updates, what changed
- automate→ recurring / scheduled work (weekly summary, daily digest, alerts)

Rules:
- Ground EVERY question in the ACTUAL tables/columns/starters above. Name real entities from the schema.
- Never invent tables or concepts not present. No generic filler.
- Each item = one plain sentence, max ~14 words, no numbering, no markdown.
- Return ONLY the JSON object, no prose, no code fences.

Example shape:
{{"build":["...","...","...","..."],"analyze":["...","...","...","..."],"brief":["...","...","...","..."],"automate":["...","...","...","..."]}}
"""


async def generate_suggested_questions(
    db,
    organization,
    current_user,
    *,
    data_source_ids: list[str] | None = None,
) -> dict:
    """Return {build,analyze,brief,automate} for the selected sources. Fail-soft."""
    ids = [str(x) for x in (data_source_ids or []) if x]
    if not ids:
        return _empty()

    # Load the selected sources (org-scoped).
    try:
        res = await db.execute(
            select(DataSource).filter(
                DataSource.id.in_(ids),
                DataSource.organization_id == organization.id,
            )
        )
        sources = list(res.scalars().all())[:_MAX_SOURCES]
    except Exception:
        return _empty()
    if not sources:
        return _empty()

    cache_key = f"{organization.id}:{','.join(sorted(str(s.id) for s in sources))}"
    hit = _CACHE.get(cache_key)
    if hit and (time.time() - hit[0]) < _TTL:
        return hit[1]

    # Build a compact grounding block per source.
    blocks: list[str] = []
    for ds in sources:
        name = _clean_name(ds.name)
        try:
            schema = await ds.prompt_schema(db) or ""
        except Exception:
            schema = ""
        schema = schema[:_SCHEMA_CHARS]
        starters = _starters(ds)
        parts = [f"Source: {name}"]
        if schema:
            parts.append(f"Schema:\n{schema}")
        if starters:
            parts.append("Existing example questions:\n- " + "\n- ".join(starters))
        blocks.append("\n".join(parts))

    model = await _resolve_model(db, organization)
    if not model:
        return _fallback(sources)

    prompt = _build_prompt(blocks)
    try:
        llm = LLM(model, usage_session_maker=async_session_maker)
        # LLM.inference is sync + runs a usage-limit pre-check that needs a worker thread.
        raw = await asyncio.to_thread(
            llm.inference, prompt, usage_scope="suggested_questions"
        )
        out = _coerce(raw, sources)
    except Exception:
        out = _fallback(sources)

    _CACHE[cache_key] = (time.time(), out)
    return out
