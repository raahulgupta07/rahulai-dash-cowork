---
name: model-describe
when: on_upload
description: Auto-write clear descriptions for every table, column, and measure in a connected semantic model (Power BI / Fabric / tabular). Microsoft says model descriptions are THE unlock for AI on Power BI — an agent answers well only when the model tells it what each object means. This skill drafts those descriptions from names, types, sample values, and attached docs, and proposes them for approval.
version: 1
scope: org
category: Analytics
when_to_use: >
  ON UPLOAD / train, over a Power BI / Fabric / tabular datasource (or any schema
  lacking descriptions). Generates human-readable descriptions for tables, columns,
  and measures → proposes as pending catalog/knowledge.
---

# model-describe

An AI agent reads a model the way a new analyst does: through its descriptions. A column
called `cust_st_cd` with no description is a guess waiting to happen; "`cust_st_cd` —
customer store code, FK to Store" makes the agent correct. MS's own guidance: descriptions
are the unlock for agentic Power BI. This skill drafts them at scale.

## The method

1. **Enumerate objects** — tables, columns, measures — from the model/schema
   (`datasource_tables`, model metadata).
2. **Draft a description for each** from: the name, data type, sample values/stats,
   pk/fk role, and any attached data-dictionary docs (`attachment-analyze` output).
3. **For measures, describe the business meaning** (what it computes + filter context),
   not the raw DAX.
4. **Keep it factual & short** — one line, grounded in evidence. No invented semantics.
5. **Propose as pending** catalog entries / knowledge for human approval; pair with
   `data-catalog-entry`.

## Interpretation rules (guardrails)

- **Evidence-grounded.** Every description traces to name + type + sample + doc — never
  invented meaning.
- **Uncertain → mark it.** If a code column's meaning isn't in any doc, say "likely" and
  flag for confirmation, don't assert.
- **Measures = business meaning**, stated in plain language + filter context.
- **Propose, never impose.** All descriptions land pending; the human owns the catalog.
- **Consistent vocabulary** across the model (same term for the same concept).

## Output shape

- **Per object:** `table/column/measure` → one-line description + evidence + confidence.
- **Low-confidence list:** objects needing human confirmation.
- All marked PENDING for review.

## Worked example

> **Model:** `Sales` table, column `cust_st_cd`, measure `[Rev MTD]`.
> **Drafts (pending):**
> - `Sales` — one row per order line; grain = order × product.
> - `cust_st_cd` — customer store code; FK → `Store[code]` (sample: S01, S02). ✓ fk.
> - `[Rev MTD]` — revenue month-to-date, sums `amount` in current-month filter context.
> **Low-confidence:** `flag_x` — not in any doc → confirm.

## Related

- `data-catalog-entry` (skill) — the catalog these descriptions populate.
- `attachment-analyze` (skill) — data-dictionary docs this reads for meanings.
- `nl2dax` (skill) — consumes these descriptions to answer against the model.
- `model-bpa` (skill) — flags models still missing descriptions.
