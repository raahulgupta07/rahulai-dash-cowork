---
name: context-packager
description: Assemble the RIGHT context for an analysis efficiently — the relevant schema, governed definitions, prior decisions, and data caveats — without dumping everything. Keeps the agent grounded and token-lean. The "load what matters, skip the rest" skill for grounding a question.
version: 1
scope: org
category: Documents
when_to_use: >
  Runs internally before answering — gather the schema, metrics, memory, and quality notes
  relevant to THIS question. Also on request: "what context do you have / what do you know
  about this data". A grounding step, not a user-facing deliverable.
---

# context-packager

Too little context and the agent guesses; too much and it drowns (and burns tokens). This
skill assembles exactly the grounding a question needs — the relevant tables, the governed
definitions, the prior decisions, the caveats — and nothing else.

## The method

1. **Resolve the entities in the question.** Which tables/columns/metrics does it touch?
   Pull only those (via `schema-mapper` + `resolve_metric`), not the whole catalog.
2. **Load governed definitions.** The metric formulas + synonyms in scope, so the answer
   uses agreed meanings.
3. **Recall relevant memory.** Prior decisions/flags/targets for this metric (`recall`) —
   the ONE relevant item, not the whole history.
4. **Attach quality caveats.** Known issues on the involved columns (from the audit) so the
   answer carries the right confidence.
5. **Trim to fit.** Rank by relevance; drop the rest. Grounding, not a data dump.

## Interpretation rules (guardrails)

- **Relevance over completeness.** Load what THIS question needs; more context is not
  better context.
- **Governed definitions first.** Always ground metrics in the semantic layer, not raw SQL.
- **Recall the ONE relevant memory.** Don't flood the answer with history.
- **Respect scope + token budget.** Never pull another org's context; keep the package lean.
- **Silent by default.** This runs under the hood; only surface it if asked.

## Output shape (internal)

- **Schema:** the few tables/columns in play + their joins.
- **Definitions:** the governed metrics involved.
- **Memory:** the one relevant prior decision, if any.
- **Caveats:** quality notes on the involved data.

## Worked example

> **Question:** "Is Digital still our best channel?"
>
> **Packaged:** `crm_calls` (channel, success cols) + governed `success_rate` definition +
> recalled memory ("flagged Digital as best on 2025-05") + caveat (channel 6% null).
> Skipped: the other 11 tables, unrelated metrics. Grounded, lean.

## Related

- `schema-mapper` · `resolve_metric` · `recall` (skills/tools) — the sources it draws from.
- `decision-memory` (skill) — the prior decisions it recalls.
