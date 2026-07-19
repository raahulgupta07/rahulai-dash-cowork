---
name: semantic-first
when: on_intent
description: Before writing raw SQL, check whether a governed metric definition already answers the question — and if so, use it. Governed definitions (from the semantic layer or from analyzed attachments) give the RIGHT number every time; raw SQL guesses the business logic. Research shows a semantic layer lifts answer accuracy by up to ~300%. This skill enforces "governed definition first, SQL fallback second."
version: 1
scope: org
category: Analytics
when_to_use: >
  On ANY question that names or implies a metric ("how many leads / what's the success
  rate / revenue / churn / active users / conversion"). Resolve the metric against the
  governed layer FIRST; only fall back to ad-hoc SQL when no governed definition exists.
  The default discipline for every quantitative answer.
---

# semantic-first

Two agents asked "how many Leads?" can give two different numbers if each writes its own
SQL — because "Lead" is a business definition, not a column. This skill makes the agent
resolve the governed definition FIRST (via `resolve_metric` / the approved knowledge),
so the number matches the business every time. Raw SQL is the fallback, not the default.

## The method

1. **Detect the metric in the question.** "leads", "success rate", "revenue", "churn" —
   map the phrase to a governed metric (synonyms included).
2. **Resolve the governed definition** via `resolve_metric` / approved knowledge (which
   `attachment-analyze` and `semantic-model-builder` populate). If found → use its exact
   formula (numerator, denominator, filters). State which definition you used.
3. **Only fall back to text-to-SQL when there is NO governed definition** — and then pull
   in maximum schema context, and offer to save the resulting definition so it's governed
   next time.
4. **Never silently redefine a governed metric.** If the user's phrasing conflicts with
   the governed definition, surface the difference rather than quietly computing your own.

## Interpretation rules (guardrails)

- **Governed definition wins.** A KPI with an approved definition is answered by that
  definition, not an improvised query — this is the accuracy guarantee.
- **Name the source.** "Using the governed *Lead* definition (call outcome ∈ Successful,
  Follow-up)" — so the user can trust and audit the number.
- **Fallback is explicit.** If no governed metric exists, say "no governed definition — I
  computed this from the raw data" and offer to save it.
- **One definition per concept.** Conflicting definitions → surface both, don't pick silently.
- **Consistency.** The same question must return the same number across sessions and agents.

## Output shape

- **Metric + definition used:** the governed formula, named, with its source.
- **The number**, computed via that definition.
- **If fallback:** a clear note that it was ad-hoc + an offer to govern it.

## Worked example

> **User:** "How many Leads did we get?"
> *(governed: Lead = call outcome ∈ {Successful, Follow-up}, from the Q&A Logic doc)*
>
> **Answer:**
> **1,544 Leads** — using the governed *Lead* definition (calls with outcome Successful
> or Follow-up, excluding Test calls), from your CRM Q&A Logic doc.
> Consistent with how the business counts Leads — not an ad-hoc query.

## Related

- `resolve_metric` (tool) — the governed-definition resolver this wraps.
- `attachment-analyze` / `semantic-model-builder` (skills) — populate the definitions.
- `metric-reconciliation` (skill) — when two numbers still disagree.
