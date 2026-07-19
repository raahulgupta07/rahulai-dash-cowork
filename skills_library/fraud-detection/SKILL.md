---
name: fraud-detection
when: on_intent
description: Flag potential fraud patterns in City Holdings' payables and procurement — duplicate payments, ghost vendors, split POs to dodge approval limits, and unusual approvals — as red-flag findings for investigation. Pick this for "check for duplicate payments", "any ghost vendors", "split POs", or "look for fraud indicators".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to screen payments/POs/vendors for fraud indicators — duplicate or
  double payments, fictitious/ghost vendors, PO splitting to evade thresholds, or suspicious approval
  patterns. Needs payment, invoice, PO and vendor-master records with amounts, dates, approvers and
  bank/tax details. Produces ranked red-flag findings with evidence — leads to investigate, not verdicts.
---

# fraud-detection

Payables fraud hides in patterns no single transaction reveals: the same invoice paid twice, a vendor
whose bank account matches an employee's, a 60M purchase chopped into two 35M POs to slip under the
approval limit. This skill runs the classic red-flag tests across City Holdings' data and surfaces the
highest-risk anomalies as **investigation leads** — the analytics that a human then adjudicates.

## The method
1. **Duplicate payments** — group by fuzzy keys and flag repeats:
   - same supplier + invoice no. + amount; same supplier + amount + date (±few days); same invoice no.
     across companies. Near-duplicate amounts (e.g. off by rounding) are a softer flag.
2. **Ghost / fictitious vendors** — vendor bank account or tax id or address/phone matching an
   employee's; vendors with sequential invoice numbers only to us; no PO/GRN ever; recently created +
   quickly paid; PO-box-only address.
3. **Split POs** — same supplier + short time window + similar items, where individual POs sit *just
   under* an approval threshold but together exceed it (threshold-hugging is the tell).
4. **Unusual approvals** — self-approval (creator = approver → `segregation-of-duties`); approvals
   outside business hours/weekends; a single approver clustered on one vendor; amounts at 9,900 when the
   limit is 10,000 (threshold clustering).
5. **Rank** each flag by MMK exposure × pattern strength; group multiple flags on one vendor/user.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period screened and the tests run.
- **These are red flags, not conclusions.** Present every hit as a FINDING with its evidence for
  investigation — never label a person or vendor "fraudulent". A duplicate is often a legitimate re-bill;
  a matching address, a genuine employee-owned supplier that's disclosed.
- **Evidence per finding is mandatory** — the exact transaction ids, amounts, dates, matched fields.
- **Rank by risk, cap the list** — a wall of low-value flags buries the real one; surface the top
  exposures first.
- Tune thresholds to cut false positives (bank-match is strong; same-amount alone is weak) and state
  them.
- Never fabricate a link; if a match is partial, say so.

## Output shape
- **Red-flag register:** finding × test × entities × MMK exposure × evidence × pattern-strength, ranked.
- **KPIs:** # duplicate-payment candidates + MMK, # ghost-vendor flags, # split-PO clusters, # unusual
  approvals.
- **So-what:** the top 3–5 leads to investigate first, with the recovery/exposure at stake.
- Hand off to `pdf-report` (investigation memo — restricted) / `excel-workbook` / `internal-controls-review`.

## Worked example
> **"Screen last quarter's payments for fraud indicators."** Top leads: **2 duplicate payments** to a
> City Mart logistics vendor — invoice LG-8841 paid twice, 3 days apart, **28M MMK recoverable**; a new
> vendor whose **bank account matches an AP clerk's** on a 44M MMK payment (ghost-vendor red flag); and
> **6 POs of 9.6M each** to one supplier in one week (split-PO under the 10M limit, 57.6M total).
> **Finding + action:** recover the 28M duplicate; refer the bank-match to internal audit for
> investigation (do not accuse); route the split POs to `segregation-of-duties` and re-approve at the
> correct level.

## Related
- `segregation-of-duties` — self-approval and creator=approver conflicts.
- `three-way-match` — no-PO/no-GRN invoices that feed ghost-vendor flags.
- `journal-anomaly` — the GL-side equivalent of these payables red flags.
