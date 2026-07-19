---
name: journal-anomaly
when: on_intent
description: Surface anomalous journal entries in City Holdings' general ledger — round numbers, weekend/late-night postings, manual entries to sensitive accounts, backdated or unbalanced entries — as risk findings for review. Pick this for "unusual journal entries", "JE testing", "manual entries to revenue", or "any suspicious postings".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to review journal entries for anomalies / JE testing, or about manual
  postings to sensitive accounts, off-hours entries, round-number or backdated journals. Needs GL
  journal lines with entry id, account, amount, debit/credit, posting date, effective/period date,
  entry type (manual/auto), and preparer/approver. Produces scored anomalous entries with reasons — an
  audit JE-testing screen.
---

# journal-anomaly

Manual journal entries are where the ledger can be bent — to hit a target, shift a cost, or hide a
plug. Auditors test JEs precisely because a well-chosen manual entry to a sensitive account, posted late
on a weekend, is the fingerprint of manipulation. This skill runs the standard JE-testing indicators
across City Holdings' GL and scores the entries most worth a human's eyes.

## The method
1. **Score each entry against risk indicators** (an entry can trip several — sum a weighted score):
   - **Round numbers** — amounts ending in many zeros (e.g. exactly 50,000,000 MMK) far above chance.
   - **Timing** — posted on weekends, holidays, or outside business hours; posted after period-end but
     dated within (a backdating tell — effective date ≪ posting date).
   - **Manual to sensitive accounts** — manual entries hitting revenue, reserves, provisions, suspense,
     intercompany, or equity (vs routine auto-postings).
   - **Preparer risk** — same person prepares *and* approves (→ `segregation-of-duties`); an unusual
     preparer for that account; first-time poster to a sensitive account.
   - **Structure** — one-sided/unbalanced, reversing-then-reposting, or entries just under an approval
     threshold.
2. **Rank** by combined score × MMK; cluster by preparer and account.
3. **Period focus:** weight entries near period-end and year-end higher — that's when manipulation
   concentrates.

## Interpretation rules (guardrails)
- Real numbers only from the GL; **MMK**; state the period and the entry population tested.
- **Indicators, not accusations.** A round weekend entry is usually a legitimate accrual or a diligent
  accountant working late — present each as a FINDING with evidence for review, never as proof.
- **Evidence per finding** — entry id, account, amount, dates, preparer, which indicators fired.
- **Score and rank; don't dump** — surface the top entries; a flat list of every manual JE is noise.
- Separate **backdating (dates diverge) from a genuine prior-period adjustment** (properly documented) —
  context decides.
- Never fabricate an indicator; if preparer/approver data is missing, note the SoD test couldn't run.

## Output shape
- **Anomaly register:** entry id × account × amount MMK × dates × preparer × indicators fired × score,
  ranked.
- **KPIs:** # entries tested, # flagged, MMK in flagged manual-to-sensitive entries, # off-hours, #
  backdated.
- **So-what:** the highest-score entries to vouch to support first.
- Hand off to `pdf-report` (JE-testing memo) / `excel-workbook` / `audit-prep-pack`.

## Worked example
> **"Run JE testing on the year-end ledger."** Of 12,400 entries, 46 flagged. Top: a **manual 80,000,000
> MMK** entry to a revenue account, posted **Saturday 23:10 two days after period-end but dated inside
> the period**, prepared and approved by the same user — every indicator fired. Also 9 round-number
> provision top-ups near year-end. **Finding + action:** vouch the 80M revenue entry to source and
> confirm the period is correct (do not assume manipulation); route the self-approved entries to
> `segregation-of-duties`; add the flagged JEs to the audit file (→ `audit-prep-pack`).

## Related
- `segregation-of-duties` — preparer = approver conflicts on entries.
- `fraud-detection` — the payables-side equivalent red flags.
- `audit-prep-pack` — where JE-testing results are filed for the auditor.
