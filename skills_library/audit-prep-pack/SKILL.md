---
name: audit-prep-pack
when: on_intent
description: Assemble City Holdings' audit-ready pack — supporting schedules, PBC (prepared-by-client) list status, and tie-outs of schedules to the general ledger — so the external audit runs without scramble. Pick this for "get ready for audit", "PBC status", "tie out this schedule to the GL", or "assemble audit support".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to prepare for an audit, track PBC-list completeness, build supporting
  schedules (AP, accruals, fixed assets, etc.), or tie schedules back to the trial balance / GL. Needs
  the GL/trial balance, sub-ledger detail, and the PBC request list. Produces schedules that tie to the
  GL, a PBC status tracker, and a list of open items — an audit-readiness pack.
---

# audit-prep-pack

Audit pain is almost always preparation pain: schedules that don't tie to the ledger, PBC items nobody
owns, reconciling differences found by the auditor instead of by us. This skill assembles the support,
proves each schedule ties to the GL, and tracks the PBC list to done — so City Holdings meets the
auditor with a clean, cross-referenced pack instead of a fire drill.

## The method
1. **Anchor on the trial balance.** Every schedule must foot to a GL account balance; that tie-out is
   the whole point of the pack.
2. **Build the key schedules** from sub-ledgers: AP aging (→ `ap-aging`), accruals, prepayments, fixed
   assets & depreciation, intercompany, revenue cut-off. Each schedule totals to its GL line.
3. **Tie-out:** for each schedule show schedule total vs GL balance and the **difference (must be 0 or
   explained)**. An unexplained difference is a FINDING to clear before the auditor sees it.
4. **PBC tracker:** map each PBC request → owner → status (not started / in progress / ready / provided)
   → the supporting file, so completeness is visible.
5. **Cut-off & completeness checks:** last-days-of-period transactions in the right period; no gaps in
   document sequences.
6. **Open-items list:** every unreconciled difference, missing document, and unowned PBC item, ranked.

## Interpretation rules (guardrails)
- Real numbers only from the ledger; **MMK**; state the period/year-end and the entity/company.
- **Tie-out is non-negotiable** — a schedule that doesn't foot to the GL is not ready; show the
  difference explicitly, never force it to zero.
- Reconciling differences are **FINDINGS to clear**, presented with the amount and the accounts, not
  hidden or netted away.
- **Completeness over polish** — a known-incomplete schedule flagged as such beats a tidy one that
  silently omits items.
- Respect the period boundary: cut-off items belong to exactly one period; don't smear them.
- Never fabricate support for a balance; an unsupported balance is itself the finding.

## Output shape
- **Tie-out summary:** each schedule → schedule total, GL balance, difference (0/explained), status.
- **PBC status tracker:** request × owner × status × file link, with % complete.
- **Open items:** unreconciled differences + missing support, ranked by MMK and risk.
- **Schedules:** the supporting workpapers themselves.
- Hand off to `excel-workbook` (schedules + tracker) / `pdf-report` (readiness memo) / `month-end-close`.

## Worked example
> **"Are we ready for the FY audit?"** PBC list 68% ready (41/60 items); the AP schedule ties to the GL
> (4,820M MMK, difference 0), but the **accruals schedule is 34M MMK short of the GL** — an unaccrued
> City Express fuel invoice — and fixed-asset additions have **no support for 3 items (210M MMK)**.
> **Finding + action:** clear the 34M accrual difference and gather the 3 asset invoices this week;
> assign owners to the 19 open PBC items so the pack is complete before fieldwork.

## Related
- `month-end-close` — the close whose output this pack evidences.
- `ap-aging` / `pnl-consolidation` — schedules that feed the tie-outs.
- `internal-controls-review` — control evidence the auditor also requests.
