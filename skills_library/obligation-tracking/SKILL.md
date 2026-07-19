---
name: obligation-tracking
when: on_intent
description: Track the deliverables, deadlines and conditions City Holdings owes (or is owed) under its contracts — reporting, payments, SLAs, milestones, insurance/warranty upkeep — and flag what's overdue, at-risk, or carries a penalty. Pick this for "what do we owe under this contract", "any missed deliverables", "obligations due", or "penalty exposure".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about contractual obligations, deliverables, milestones, SLAs or penalty
  exposure across agreements. Needs an obligations log (obligation, owner, contract, due date, status,
  penalty terms) or the contracts to extract them from. Produces an obligation register aged by due date
  with penalty exposure — an operational compliance read, not a legal opinion on breach.
---

# obligation-tracking

Every contract is a list of promises with dates on them, and the expensive ones are the promises no one
is tracking — a quarterly report to a lender, an insurance certificate to renew, an SLA credit that
triggers on a missed milestone. This skill turns City Holdings' contracts into a live obligation register,
ages each item against its deadline, and prices the penalty for missing it, so "we're compliant" becomes
"6 obligations overdue, one carrying a 50M MMK SLA credit".

## The method
1. **Extract each obligation** — what's owed, by whom (City entity or counterparty), under which contract,
   the due date/cadence (one-off vs recurring), and the consequence of missing it (penalty, credit, breach).
2. **Set status** — not-due / due-soon / **overdue** / done / waived. Derive from the due date; don't trust
   a "done" that has no evidence attached.
3. **Age the open items** — days-past-due for overdue, days-to-due for upcoming. Obligation aging buckets
   **0–7 / 8–30 / 31–90 / >90 days** past due; a recurring obligation is re-aged each cycle.
4. **Price the penalty** — attach the MMK penalty/LD/SLA-credit or the breach consequence to each open item;
   an obligation with a hard financial penalty ranks above a soft one regardless of age.
5. **Rank the action list** — overdue-with-penalty first, then due-soon-high-value, so the owner sees the
   costliest miss at the top.

## Interpretation rules (guardrails)
- Real obligations, dates and penalty amounts only; **cite the clause**. **Never invent a deadline, a
  penalty figure, or a "done" status** — an unproven completion is *open*, not done.
- **State the as-of date**; an aging report is only valid for the day it runs.
- **Overdue ≠ breach.** Report an overdue obligation as a FINDING with its evidence and penalty exposure —
  whether it constitutes breach or triggers a penalty is legal's determination. This is analysis, **not
  legal advice**.
- Currency **MMK**. A hard-penalty obligation outranks raw age — one 50M MMK SLA credit ≫ ten trivial
  late reports.
- A missing owner or missing due date is a finding in itself ("un-owned obligation — can't be enforced").

## Output shape
- **Obligation register:** each open item → obligation, owner, contract, due date, status, aging bucket,
  penalty MMK.
- **Overdue + at-risk list:** ranked by penalty × age; the ones that cost money if missed.
- **So-what:** the 1–3 obligations to close this week and who owns each.
- Hand off to `pdf-report` (obligations memo) / `excel-workbook` (the register) / `dashboard-pro`.

## Worked example
> **"What are we behind on across our supplier contracts?"** 340 tracked obligations; **6 overdue**. Top:
> a cold-chain SLA report to a distributor **12 days overdue** carrying a **50M MMK service credit**
> (0–30 bucket, HIGH); a lapsed insurance certificate on the Yangon DC lease (breach-risk, flag for legal).
> 14 due in the next 30 days incl. two lender reporting obligations. **Finding + action:** file the SLA
> report and renew the certificate this week to stop the 50M credit and the lease breach exposure; assign
> the two lender reports before quarter-end. Analysis only — legal to confirm any breach.

## Related
- `contract-analysis` / `contract-lifecycle` — where obligations are born and when they expire.
- `regulatory-compliance` — statutory obligations that sit alongside the contractual ones.
- `covenant-compliance` — the financial-covenant cousin of lender reporting obligations.
