---
name: data-privacy
when: on_intent
description: Track City Holdings' personal-data processing posture — processing inventory, lawful basis/consent coverage, data-subject requests (DSRs) and breach log — and surface the gaps, overdue DSRs and reportable incidents. Pick this for "our data-privacy status", "DSR backlog", "consent coverage", or "any data breaches to report".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about personal-data processing, consent/lawful basis, data-subject requests,
  or data-breach status across the group. Needs a processing register (activity, data categories, lawful
  basis, consent records), a DSR log (type, received, due, status), and a breach log (incident, date,
  severity, reported). Produces a privacy-posture read with DSR aging and breach status — NOT legal advice
  on privacy-law application.
---

# data-privacy

Personal data is a liability that accrues quietly: a processing activity with no lawful basis, a
data-subject request past its statutory clock, a breach that should have been reported and wasn't. This
skill keeps City Holdings' privacy posture visible — what personal data the group processes and why,
whether consent covers it, whether DSRs are answered in time, and whether breaches are logged and reported
— so "we handle data carefully" becomes "3 processing activities with no lawful basis, 2 DSRs overdue, 1
breach unreported".

## The method
1. **Processing inventory** — each activity that touches personal data: data categories (incl. any
   sensitive), purpose, lawful basis, retention, and whether it's shared with third parties/processors.
2. **Consent / basis coverage** — for consent-based processing, consent records / in-scope subjects =
   coverage %; flag activities with **no lawful basis** or missing consent (HIGH). Sensitive-data
   processing without an explicit basis is top-signal.
3. **DSR aging** — each data-subject request (access, erasure, correction, objection) → days-to-statutory-
   deadline / days-overdue; bucket **within-SLA / due-soon / overdue**. Default statutory clock per the
   applicable regime; state the assumed number of days.
4. **Breach log** — each incident → severity, contained?, reportable? (assess against a threshold),
   reported-on-time? Flag **reportable-but-unreported** and any past the notification window.
5. **Rank the gaps** — no-basis processing and unreported reportable breaches first, then overdue DSRs,
   then under-consent activities.

## Interpretation rules (guardrails)
- Real activities, DSRs, dates and breach records only; **never fabricate a lawful basis, a consent figure,
  a DSR date, or a breach detail**. Missing basis = "no basis recorded" (a finding), not "assumed legitimate".
- **State the as-of date** and the statutory clock assumed (jurisdiction/regime) — DSR and breach windows
  are regime-specific.
- Handle the data itself with maximum care: **work on metadata/counts, never expose actual PII** in an
  output; aggregate and redact. PII care is non-negotiable.
- This is a **privacy-posture read, NOT legal advice** — whether a basis is valid, whether a breach is
  legally reportable, or how a regime applies is legal/DPO's determination. Flag "assess reportability",
  don't conclude it.
- "Reportable but unreported" and "sensitive data, no basis" are the two highest-signal findings — never
  bury them under routine DSR counts.

## Output shape
- **Processing inventory:** activity → data categories, purpose, lawful basis, consent %, third-party share.
- **DSR aging:** open requests bucketed within-SLA / due-soon / overdue.
- **Breach status:** incidents → severity, reportable?, reported-on-time?; the unreported/late ones flagged.
- **So-what:** no-basis activities, reportable-unreported breaches, overdue DSRs to action now.
- Hand off to `pdf-report` (DPO memo, redacted) / `excel-workbook` / `dashboard-pro`.

## Worked example
> **"What's our data-privacy exposure?"** 47 processing activities: **3 with no lawful basis recorded**
> (one processing **sensitive HR data — HIGH, flag for DPO**); consent coverage on the loyalty programme at
> 88%. DSRs: 14 open, **2 erasure requests overdue** (past the assumed 30-day clock). Breach log: 1
> incident 9 days ago, severity medium, **not yet assessed for reportability** (**HIGH — window may be
> closing**). **Finding + action:** get the DPO to assess the breach reportability today, answer the two
> overdue DSRs, and establish a lawful basis for the sensitive-HR activity. Posture read on metadata only —
> reportability and basis validity are the DPO/legal's call; no PII surfaced.

## Related
- `regulatory-compliance` — the broader statutory obligations privacy sits within.
- `risk-register` — where privacy exposure registers as an enterprise risk.
- `policy-management` — the data-privacy policy and its attestation coverage.
