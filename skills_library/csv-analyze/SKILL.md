---
name: csv-analyze
when: on_upload
description: Read an attached CSV / flat file the way an analyst opens it — infer real column types, spot the delimiter/header/encoding quirks, find keys and categoricals, flag dirty values — and turn it into governed knowledge: field meanings, candidate keys, and data-quality notes. Complements attachment-analyze (which mines documents) by handling raw tabular attachments.
version: 1
scope: org
category: Analytics
when_to_use: >
  ON UPLOAD when a CSV / TSV / flat tabular file is attached or ingested. Profiles the
  columns and proposes field meanings + quality flags as pending knowledge. For pptx/
  docx/xlsx/pdf, use attachment-analyze instead.
---

# csv-analyze

A CSV arrives as text: everything is a string until someone decides `qty` is an integer,
`2026-07-11` is a date, and `st_cd` is a category with 12 values. Guess the types wrong
and every downstream number is off. This skill does that inference explicitly and turns
the file into cataloged, quality-checked knowledge.

## The method

1. **Parse robustly.** Detect delimiter (`,`/`;`/tab), header row, encoding, quote style;
   note ragged rows.
2. **Infer real types per column** from the values: integer / decimal / date / boolean /
   categorical / free text / id. Report the evidence (sample values, % parseable).
3. **Find structure:** candidate keys (unique columns), low-cardinality categoricals
   (list the levels), obvious foreign keys (names matching other tables).
4. **Flag quality:** nulls/blanks, mixed types in a column, out-of-range values,
   inconsistent categories ("US"/"USA"/"U.S."), duplicate rows, thousands/locale number
   formats.
5. **Propose as pending:** field meanings + a short data-quality note; hand structural
   issues to `data-quality-audit`, meanings to `data-catalog-entry`.

## Interpretation rules (guardrails)

- **Evidence-based types.** Assign a type only when the values support it; report % that
  parse, don't silently coerce.
- **Report, don't clean.** Flag dirty values as pending notes; never overwrite the file.
- **Categoricals list their levels** so the agent knows the domain.
- **Locale-aware.** Recognize `1.234,56` vs `1,234.56`; state the assumption.
- **Propose, never impose.** Meanings + flags land pending for approval.

## Output shape

- **Schema inferred:** column → type + % parseable + sample.
- **Keys & categoricals:** candidate keys, categorical columns + levels, likely FKs.
- **Quality flags:** nulls, mixed types, inconsistent categories, dupes.
- All PENDING for review.

## Worked example

> **File:** `leads.csv` (`;`-delimited, UTF-8, header present).
> **Schema (pending):** `id` — int, unique → candidate key. `outcome` — categorical
> {Successful, Follow-up, Test} (3 levels). `amount` — decimal, locale `1.234,56` →
> parsed as EU. `date` — date, 100% parse.
> **Quality:** `region` mixes "US"/"USA" (2 spellings) · 4 duplicate `id`s · 12 blank
> `amount`. → hand to `data-quality-audit`.

## Related

- `attachment-analyze` (skill) — mines pptx/docx/xlsx/pdf DOCUMENTS (this handles CSVs).
- `data-quality-audit` (skill) — deep-dives the quality flags this raises.
- `data-catalog-entry` (skill) — the field meanings this proposes.
- `schema-mapper` (skill) — maps these columns into the working schema.
