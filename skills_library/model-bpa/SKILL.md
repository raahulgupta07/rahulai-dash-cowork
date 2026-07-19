---
name: model-bpa
when: on_upload
description: Run a Best-Practice Analyzer pass over a connected semantic model (Power BI / Fabric / tabular) — the Tabular-Editor BPA discipline — and report what's wrong: missing descriptions, no marked date table, columns that should be hidden, unused columns, missing relationships, bad data types, measures without format strings. A model that fails BPA answers AI questions badly; this skill finds the fixes.
version: 1
scope: org
category: Analytics
when_to_use: >
  ON UPLOAD / train over a Power BI / Fabric / tabular datasource, or on demand to audit
  model health. Produces a prioritized list of best-practice violations + fixes as
  pending recommendations.
---

# model-bpa

An agent is only as good as the model it queries. Missing descriptions, no date table,
hidden-that-should-be-visible, unused columns bloating memory — these are why AI answers
degrade. The Tabular Editor BPA codified the rules; this skill applies them and reports
what to fix, ranked by impact on both performance and agent accuracy.

## The method

1. **Inventory the model** — tables, columns, measures, relationships, date table,
   formatting, descriptions (from metadata + `datasource_tables`).
2. **Check the BPA rule families:**
   - **AI-readiness:** objects missing descriptions; no marked date table; cryptic names.
   - **Performance:** unused columns, high-cardinality text keys, columns that should be
     integer keys, bidirectional relationships that could be single.
   - **Modeling:** missing relationships, inactive relationships never used, wrong data
     types, measures without format strings.
   - **Hygiene:** columns that should be hidden, calculated columns better as measures.
3. **Rank by impact** — accuracy-blocking (no descriptions/date table) first, then
   performance, then cosmetic.
4. **Propose fixes as pending** recommendations; hand description gaps to `model-describe`.

## Interpretation rules (guardrails)

- **Accuracy first.** AI-readiness violations (no descriptions, no date table) outrank
  cosmetic ones — they're why the agent guesses.
- **Evidence per finding.** Each violation names the object + the rule + why it matters.
- **Fix, don't just flag.** Every finding pairs with a concrete remediation.
- **Propose, never impose.** All land as pending recommendations for the model owner.
- **No false alarms.** Only flag a rule when the metadata actually shows the violation.

## Output shape

- **Findings, ranked:** object → rule violated → impact (accuracy/perf/hygiene) → fix.
- **Top fixes:** the 3 that most improve agent accuracy.
- All PENDING for the model owner.

## Worked example

> **Model audit (pending):**
> 1. **[Accuracy]** 40/52 columns have no description → agent guesses meanings.
>    Fix: run `model-describe`.
> 2. **[Accuracy]** No marked date table → time intelligence unreliable. Fix: mark `Date`.
> 3. **[Perf]** `Sales[note]` (high-cardinality text) unused in any report → hide/remove.
> 4. **[Modeling]** `[Rev]` has no format string → shows raw. Fix: `#,0`.
> **Top 3 for accuracy:** #1, #2, and adding relationship `Sales→Store`.

## Related

- `model-describe` (skill) — fixes the missing-description findings.
- `dax-optimize` (skill) — fixes the slow-measure findings.
- `data-quality-audit` (skill) — the data-side analogue of this model-side audit.
