---
name: statutory-reporting
when: on_intent
description: Prepare the City Holdings group statutory / annual financial statements — the primary statements, disclosures and prior-year comparatives — for the reporting/board and audit cycle. Real ledger numbers only, MMK, period-stated, comparatives mandatory.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "prepare the statutory accounts / annual financial statements /
  audited financials / year-end statements / statement of financial position". Data needed: trial
  balance / GL by entity, prior-year signed-off statements, group structure. Output: the four primary
  statements + note references + comparatives, ready for pdf-report and audit.
---

# statutory-reporting

Statutory statements are the legally-filed, audited record — they must tie to the ledger to the kyat and
present a full prior-year comparative. This skill builds the City Holdings group primary statements and the
disclosure scaffold that the auditors and Registrar expect. At group level it consolidates each operating
company and eliminates inter-company balances, so the group is presented as a single economic entity.

## The method

1. **Statement of financial position (balance sheet).** Assets = liabilities + equity — prove it balances.
   Current vs non-current split; each line = current year and prior year, MMK.
2. **Statement of profit or loss + OCI.** Revenue → cost of sales → gross profit → operating expenses →
   EBIT → finance costs → PBT → tax → profit; then OCI items (FX translation, revaluation).
3. **Statement of changes in equity.** Opening equity → profit → dividends → other movements → closing,
   per component (share capital, retained earnings, reserves).
4. **Statement of cash flows.** Operating (indirect: PBT + non-cash − working-capital movements),
   investing, financing → net movement → closing cash, reconciled to the balance sheet cash line.
5. **Comparatives + consolidation.** Every statement shows the prior period; inter-company revenue, balances
   and unrealised profit eliminate to zero; note the accounting framework (IFRS or Myanmar GAAP) applied.
6. **Note references.** Tag each line to its disclosure note (revenue → Note 3, PPE → Note 8, etc.).

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated** — statements must tie to the trial balance exactly.
- **Comparatives are mandatory** — a statutory statement without the prior year is incomplete.
- **The balance sheet must balance and cash must reconcile** — never force a plug; flag any imbalance.
- **Never fabricate a disclosure figure**; where data is missing mark "to be confirmed", not a guess.
- **State the framework and the reporting entity** (group vs company) on every statement.

## Output shape

- **Four primary statements**, current + prior year, MMK, consolidated.
- **Note-reference map** linking each line to its disclosure.
- **Consolidation/elimination summary** and the framework note.
- Hand off to `disclosure-notes` (the notes themselves) and `pdf-report` (the bound statutory report);
  supporting schedules via `excel-workbook`.

## Worked example

> **City Holdings Group — Statement of Financial Position (extract), as at 30-Sep-2026, MMK:**
> Non-current assets **214.8bn** (PY 198.2bn) · Current assets **176.3bn** (PY 162.9bn) →
> **Total assets 391.1bn** (PY 361.1bn). Equity **203.4bn**, Non-current liabilities **96.2bn**,
> Current liabilities **91.5bn** → **Total 391.1bn** — balances. Cash 41.2bn ties to the cash-flow close.
> Framework: IFRS as adopted; consolidated (7 subsidiaries, inter-co of 18.6bn eliminated).

## Related

- `disclosure-notes` (skill) — the financial-statement notes these primary statements reference.
- `ifrs-adjustments` (skill) — the local-GAAP-to-IFRS bridge feeding these numbers.
- `account-reconciliation` (skill) — proves each line ties to the ledger before it lands here.
