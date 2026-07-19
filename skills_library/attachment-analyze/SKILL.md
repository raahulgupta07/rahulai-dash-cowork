---
name: attachment-analyze
when: on_upload
description: Read the documents a user attached to an agent — PowerPoint, Word, Excel, PDF, CSV notes — and pull out the analytical substance the agent should KNOW: metric definitions (how a KPI is calculated), business rules, thresholds, field meanings, and domain context. Turns a pile of attachments into governed, quotable knowledge instead of dead files. The skill that makes the agent smarter with every document you give it.
version: 1
scope: org
category: Documents
when_to_use: >
  ON UPLOAD — runs at train time over the agent's attached documents (the ingested
  knowledge). Extracts definitions/rules/meanings and proposes them as PENDING
  knowledge for approval. Especially valuable when a doc defines KPIs (e.g. "a Lead =
  …", "Success rate = …") that the raw data columns alone don't explain.
---

# attachment-analyze

Data columns tell you WHAT is stored; the attached documents tell you what it MEANS.
A "CRM Q&A Logic" doc that says *"a Lead = a call with outcome Successful or Follow-up"*
is worth more than any column profile — it's the definition the agent must use to answer
correctly. This skill mines that meaning out of every attachment and proposes it as
governed knowledge, so answers match the business, not a guess.

## The method

1. **Read each attached document** (the ingested text of the pptx / docx / xlsx / pdf).
   Identify its type: a spec, a glossary, a KPI-logic doc, an SOP, a data dictionary.
2. **Extract the analytical substance — only what's actually written:**
   - **Metric definitions** — the exact formula/logic for each KPI ("Lead = …",
     "Success rate = successful / total"). Capture numerator + denominator + filters.
   - **Business rules & thresholds** — "exclude test accounts", "a call under 10s is a
     misdial", "target = 65%".
   - **Field meanings** — what a coded column means ("st_cd = store code").
   - **Domain context** — entities, segments, the business the data describes.
3. **Cross-check against the real schema.** Only propose a definition if the columns it
   references actually exist in the profiled data. Flag definitions that reference
   missing columns rather than inventing them.
4. **Propose as PENDING knowledge** — each definition/rule as a governed metric or a
   plain-language knowledge note, scoped to this agent, for human approval.

## Interpretation rules (guardrails)

- **Quote, don't invent.** Every definition must trace to a line in a document. If the
  doc is vague, say so — never fabricate a formula.
- **Definitions beat columns.** When a doc defines a KPI, that governed definition wins
  over an ad-hoc SQL guess — this is the accuracy unlock.
- **Map to real columns.** A definition that references a column not in the schema is a
  mismatch to flag, not a metric to publish.
- **Propose, never impose.** Everything lands pending; the human owns the governed meaning.
- **Scope + privacy.** Per-agent/org; never leak one agent's docs to another; flag PII.

## Output shape

- **Definitions found:** each KPI → its exact logic (num/den/filters) + the doc it came from.
- **Rules & thresholds:** the business constraints stated in the docs.
- **Field meanings:** coded columns explained.
- **Mismatches:** definitions referencing columns the data doesn't have.
- All marked PENDING for Review.

## Worked example

> **Attachments:** a "CRM Q&A Logic" doc + a "Definitions" sheet.
>
> **Definitions found (pending):**
> - **Lead** = a call whose outcome is *Successful* or *Follow-up* (per Q&A Logic doc,
>   §2). References column `Call Outcome` ✓ exists.
> - **Success rate** = Successful calls / total calls (Definitions sheet). ✓
> **Rules:** exclude `Call Type = Test`. Target success rate 65%.
> **So what:** the agent will now answer "how many Leads" using the doc's definition,
> not a guess — approve these to lock it in.

## Related

- `semantic-model-builder` (skill) — turns these definitions into governed metrics.
- `data-catalog-entry` (skill) — the field meanings this finds.
- `semantic-first` (skill) — makes the agent USE these definitions before raw SQL.
- knowledge ingestion (platform) — supplies the extracted document text this reads.
