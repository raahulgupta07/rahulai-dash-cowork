---
name: schema-linking
when: on_intent
description: Before writing any SQL, pick the RIGHT tables and columns — across every connected source — that actually answer the question. Schema linking (mapping the words in a question to the exact tables/columns) is the single biggest failure point in text-to-SQL: the model queries the wrong table or joins the wrong key and returns a confident wrong number. This skill makes table/column selection an explicit, checked step.
version: 1
scope: org
category: Analytics
when_to_use: >
  On ANY data question that will become SQL, ESPECIALLY when more than one datasource /
  schema is connected. Run BEFORE query generation to bind question terms to real
  tables, columns, and join keys — and to reject columns that don't exist.
---

# schema-linking

A question says "revenue by region last quarter." Three tables have a `region`, two
have an `amount`, and only one join key is correct. Guess wrong → wrong number, stated
confidently. Schema linking makes the binding explicit BEFORE any SQL is written.

## The method

1. **Extract the entities & measures from the question** — nouns ("customer", "region"),
   measures ("revenue", "count"), filters ("last quarter"), grain ("by month").
2. **Bind each to a real object** using the profiled schema (`datasource_tables`:
   table names, columns, types, pks/fks). Prefer columns whose name/semantics match;
   use approved field meanings (`data-catalog-entry`) and synonyms.
3. **Resolve joins by declared keys.** Use pk/fk metadata to choose join paths; never
   invent a join on same-named columns of different meaning.
4. **Pick the source when several are connected.** If two datasources both have the
   entity, choose by grounding (which one the agent/question is scoped to, freshest,
   governed) — hand off to `source-router` when it's genuinely ambiguous.
5. **Reject the impossible.** A referenced column that doesn't exist is a mismatch to
   surface — not a column to hallucinate.

## Interpretation rules (guardrails)

- **Bind to real objects only.** Every table/column named must exist in the schema.
- **Right key, not same name.** Join on declared pk/fk relationships, not coincidental
  column names.
- **One grain.** State the grain (row = ?) so aggregates aren't double-counted across joins.
- **Cross-source is explicit.** Never silently union two sources; name which source each
  field comes from.
- **Ambiguity surfaces.** If two bindings are equally valid, say so and pick the governed one.

## Output shape

- **Bindings:** each question term → `source.table.column` (+ type).
- **Join plan:** the pk/fk path, with grain stated.
- **Chosen source(s):** and why.
- **Mismatches:** terms that map to nothing real — flagged, not invented.

## Worked example

> **Question:** "revenue by region last quarter"
>
> **Bindings:** revenue → `sales.orders.amount` (numeric) · region →
> `sales.customers.region` · last quarter → `sales.orders.order_date` ∈ [Q-1].
> **Join:** `orders.customer_id = customers.id` (declared fk). Grain = one order.
> **Source:** `sales` (only source with orders). **Mismatch:** none.
> → safe to generate SQL.

## Related

- `source-router` (skill) — when the RIGHT source itself is ambiguous.
- `data-catalog-entry` (skill) — the field meanings this binds against.
- `query-validation` (skill) — checks the SQL this enables.
- `semantic-first` (skill) — try a governed metric before this SQL path at all.
