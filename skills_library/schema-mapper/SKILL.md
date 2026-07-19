---
name: schema-mapper
description: Understand an unfamiliar dataset's structure — tables, columns, primary/foreign keys, and how tables join. Infers relationships from explicit FKs AND naming patterns (user_id → users.id), finds multi-hop join paths, and produces a data dictionary + join guide. Answers "how do these tables connect" before any cross-table analysis.
version: 1
scope: org
category: Operations
when: on_upload
when_to_use: >
  (1) ON UPLOAD — auto-run when new tables land, so the agent knows the joins before it's
  asked to combine them. (2) ON INTENT — "how do these tables relate / how do I join X and Y
  / what connects to customers / show the schema / where does this column live". Prereq for
  any query that spans more than one table.
---

# schema-mapper

An agent that doesn't know how tables join will either refuse cross-table questions or
join them wrong. This skill maps the structure once so every later query has a correct,
confident join path — "revenue by region" works even when revenue and region live in
different tables.

## The method

1. **Discover** — list tables + columns in scope (via `inspect_data` / profiling output).
2. **Extract metadata** — per column: type, nullability, primary key, declared FKs,
   cardinality (distinct count → key vs dimension vs measure).
3. **Infer relationships** — combine (a) explicit FKs [HIGH confidence] with (b) naming
   patterns: `<name>_id` → `<name>s.id`, matching column names across tables, shared value
   domains [MEDIUM confidence]. Label every edge with its confidence.
4. **Find join paths** — BFS over the relationship graph so any two tables get a concrete
   path, including multi-hop through an intermediate table.
5. **Data dictionary** — one searchable catalog: table · column · type · role · key · note.
6. **Join guide** — per source table, the common joins as ready SQL fragments.

## Interpretation rules (guardrails)

- **Confidence is load-bearing.** Never silently join on an inferred (MEDIUM) key as if it
  were declared — state the assumption and let it be corrected.
- **Cardinality reveals grain.** A "key" that isn't unique is really a dimension; flag it —
  joining on it fans out rows and double-counts.
- **Name collisions ≠ relationships.** `id` in two tables isn't a join unless the value
  domains actually overlap; check before asserting.
- **Multi-hop costs.** Prefer the shortest join path; a 3-hop join multiplies fan-out risk.
- **Respect scope.** Map only the pinned/uploaded tables; don't reach across data sources.

## Output shape

- **Map:** the tables + the edges (with HIGH/MEDIUM confidence), as a compact list or ERD.
- **Dictionary:** column catalog with role + key flags.
- **Joins:** the top join paths as copy-ready SQL, shortest first.

## Worked example

> **On upload of `orders`, `customers`, `regions`:**
>
> **3 tables, 2 joins found.**
> - `orders.customer_id` → `customers.id` [HIGH — declared FK]
> - `customers.region_code` → `regions.code` [MEDIUM — name+value match]
> - **Revenue by region** path: `orders ⋈ customers ⋈ regions` (2 hops).
> - Grain note: `customers.region_code` is 1:1 with a region — safe, no fan-out.

## Related

- `data-profile` (skill) — column roles/cardinality feed the key inference.
- `data-quality-audit` (skill) — uses these FKs for the referential-integrity check.
- `semantic-model-builder` (skill) — turns this map into a governed semantic layer.
