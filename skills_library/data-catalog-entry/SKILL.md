---
name: data-catalog-entry
description: Produce standardized metadata for a data asset — a plain-language description of what each table and column means, its type, grain, owner, freshness, and caveats. Makes data discoverable and self-explaining so users (and the agent) know what a column IS without asking. The documentation layer over raw schema.
version: 1
scope: org
category: Analytics
when: on_upload
when_to_use: >
  (1) ON UPLOAD — auto-describe new tables/columns so the source is self-documenting from
  ingest. (2) ON INTENT — "what is this column / document this table / what does <field>
  mean / catalog this data". Outputs land as knowledge the agent can recall later.
---

# data-catalog-entry

A column named `st_cd` means nothing until someone says "store code". This skill writes
that description once — for every table and column — so the data explains itself and the
agent never guesses at meaning. Turns a raw schema into a catalog.

## The method

1. **Describe each table.** One line: what it holds, its grain (one row per what), rough
   row count, source, refresh cadence, owner if known.
2. **Describe each column.** Plain name → meaning, type, unit, allowed values (for low-
   cardinality categoricals), and any caveat ("nullable when pending", "excludes tax").
3. **Classify role + sensitivity.** measure / dimension / key / date; flag PII.
4. **Note caveats.** Known quality issues, deprecations, "use X instead", timezone.
5. **Persist as knowledge.** Store the catalog so `recall` / hybrid search surfaces a
   column's meaning whenever it's referenced.

## Interpretation rules (guardrails)

- **Plain language, business-first.** "Store code (links to stores table)", not
  "varchar(8) FK". The reader is a business user.
- **Infer, then mark inference.** Guess meaning from name + values, but label guesses so a
  human can correct — don't assert an unverified meaning as fact.
- **Flag PII.** Any personal identifier gets a sensitivity tag; catalog respects scope.
- **Keep it current.** Note the as-of date; a stale caveat misleads.

## Output shape

- **Table card:** name · what it is · grain · rows · freshness · owner.
- **Column table:** column · plain meaning · type/unit · role · caveat.
- **Persisted:** confirmation the agent will recall these meanings later.

## Worked example

> **On upload of `stores.csv`:**
>
> **stores** — one row per retail store · 214 rows · uploaded today.
> | column | meaning | type | role |
> |---|---|---|---|
> | st_cd | store code (unique id) | text | key |
> | region | sales region | text | dimension |
> | opened_dt | store open date | date | date |
> | sqm | floor area (m²) | number | measure |
> Now "sales by region" and "sqm" resolve without asking what they mean.

## Related

- `schema-mapper` (skill) — the structure this annotates.
- `semantic-model-builder` (skill) — governed metrics on top of these columns.
- `sql-to-business-logic` (skill) — explains queries using these plain names.
- `remember` / `recall` (tools) — persist + retrieve the catalog.
