---
name: disclosure-notes
when: on_intent
description: Draft the financial-statement notes for the City Holdings group statutory reporting/board cycle — revenue disaggregation, leases, related-party, contingencies and the rest — each note tying to its primary-statement line. Real numbers only, MMK, comparatives shown.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "prepare the notes to the accounts / disclosure notes / note X /
  related-party disclosure / lease note / contingent-liability note / revenue breakdown note". Data
  needed: the primary statements, GL detail by category, lease and contract registers, related-party
  ledger. Output: drafted notes with figures + comparatives, ready for pdf-report and audit.
---

# disclosure-notes

The notes are where the statutory statements are explained and disaggregated — the balance sheet says
"PPE 214.8bn", the note says what it is, how it moved and how it is measured. This skill drafts the City
Holdings group notes so each ties exactly to its primary-statement line and carries the prior-year
comparative. At group level, related-party and inter-company disclosure is central because the group spans
many commonly-controlled operating companies.

## The method

1. **Revenue disaggregation (Note).** Split group revenue by segment, product line and geography; state the
   recognition basis (point-in-time vs over-time). Must sum to the P&L revenue line.
2. **Leases (Note).** Right-of-use assets and lease liabilities: opening → additions → depreciation/interest
   → payments → closing; maturity profile of undiscounted lease payments (< 1yr, 1–5yr, > 5yr).
3. **Related-party (Note).** Transactions and balances with parent, subsidiaries, associates, key management
   — value of transactions, year-end receivable/payable, terms. Names/relationships stated.
4. **Contingencies & commitments (Note).** Guarantees, litigation, capital commitments — nature, best
   estimate of the amount (or "not reliably estimable"), and whether provided or disclosed only.
5. **Tie-out.** Every note total reconciles to its primary-statement line; every note shows the comparative.

## Interpretation rules (guardrails)

- **Real numbers only, MMK, comparatives shown** — a note figure must equal the statement line it supports.
- **Never fabricate a disclosure** — if a contingency amount isn't reliably estimable, say so; don't invent one.
- **Related-party completeness matters** — disclose all commonly-controlled group transactions, not a subset.
- **State the measurement basis** each note relies on (fair value, amortised cost, cost).
- **Flag estimates and judgements** explicitly (ECL assumptions, useful lives, litigation outcomes).

## Output shape

- **Note set**, each with current + prior year, tied to its statement line.
- **Reconciliation column** proving each note total to the primary statement.
- **Judgements & estimates** called out where the note depends on them.
- Hand off to `statutory-reporting` (assembles these into the statements) and `pdf-report` (bound notes);
  supporting registers via `excel-workbook`.

## Worked example

> **City Holdings — Note 12: Related-party transactions (extract), FY26, MMK:**
> Sales to fellow subsidiaries **18.6bn** (PY 15.1bn) — FMCG supply at arm's-length list less 8%; year-end
> receivable **3.2bn** (PY 2.7bn), unsecured, interest-free, settled within 60 days. Management fee to
> parent **1.4bn**. Key-management remuneration **2.1bn**. All balances eliminate on consolidation and are
> disclosed here at company level. **Note 9 (Leases):** ROU assets closed at **22.4bn** (PY 19.8bn);
> lease liability **23.1bn**, of which 4.9bn due < 1yr.

## Related

- `statutory-reporting` (skill) — the primary statements these notes support.
- `ifrs-adjustments` (skill) — supplies the IFRS16 lease and ECL figures behind the lease/impairment notes.
- `account-reconciliation` (skill) — proves each note ledger balance before disclosure.
