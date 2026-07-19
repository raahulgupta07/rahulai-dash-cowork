---
name: internal-controls-review
when: on_intent
description: Test City Holdings' key financial controls — approval limits, three-way match, segregation of duties, master-data changes — against transaction data and report exceptions and control gaps. Pick this for "test our controls", "are controls working", "control exceptions", or "where are our control gaps".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to test whether financial controls are operating, to find control
  exceptions or gaps, or for a controls health read. Needs transactions with approver, amount, date,
  and the control rule set (approval thresholds, required match, SoD rules). Produces per-control
  pass/exception counts with exception rate and severity — an operating-effectiveness assessment.
---

# internal-controls-review

Controls exist on paper; this skill checks they actually fired. An approval limit that's routinely
bypassed, a three-way match that's skipped, a duty that isn't segregated — each is an open door to
error and fraud. For a multi-company group like City Holdings, testing key controls against real
transactions turns "we have controls" into "here's the evidence they work, and here's where they don't".

## The method
1. **Define the key controls to test** and their rule, e.g.:
   - **Approval limits** — every payment/PO above a threshold has an approver at the right level.
   - **Three-way match** — invoices matched to PO + GRN (delegate to `three-way-match`).
   - **Segregation of duties** — creator ≠ approver ≠ payer (delegate to `segregation-of-duties`).
   - **Master-data changes** — vendor bank/detail changes are authorised and logged.
2. **Test the whole population, not a sample**, where data allows — deterministic rules over all rows
   beat a 25-item pick.
3. **Exception rate** per control = exceptions / population; classify severity by MMK exposure and
   control criticality (a bypassed approval on a 500M payment ≫ a 200K one).
4. **Root-cause bucket** each exception: override, missing step, timing, or design gap (the control
   can't even be enforced from the data — a *gap*, worse than a lapse).
5. **Roll up** to a control-by-control scorecard: Effective / Exceptions-noted / Deficient.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period and population tested (and any exclusions).
- Report exceptions as **FINDINGS with evidence** (the transaction ids, amounts, approvers) — never as
  accusations of wrongdoing; intent is management's call.
- **Distinguish a lapse from a gap:** a control that failed once vs a control that can't be evidenced at
  all. The gap is the more serious finding.
- **Severity = criticality × exposure**, not raw count; one high-value override outranks 50 trivial ones.
- Don't declare a control "effective" from a clean sample if the population wasn't tested — say what was
  covered.
- Never fabricate a control result; if the data can't test a control, say "not testable" and flag it.

## Output shape
- **Control scorecard:** each key control → population, exceptions, exception rate, severity, verdict
  (Effective / Exceptions / Deficient).
- **Exception detail:** transaction-level evidence per finding (id, amount MMK, approver, rule breached).
- **Gaps:** controls that couldn't be evidenced from the data.
- Hand off to `audit-prep-pack` (into the audit file) / `pdf-report` (control memo) / `dashboard-pro`.

## Worked example
> **"Test our payment approval and match controls for Q2."** Approval-limit control: 4,120 payments,
> **37 exceptions** — payments above the 50M MMK threshold approved by a below-limit manager, 1.9bn MMK
> exposure; verdict Deficient. Three-way match: 96% matched (→ `three-way-match`), Exceptions-noted.
> Vendor-bank-change control: **not testable** — no change log captured (a gap). **Finding + action:**
> re-approve the 37 over-limit payments at the correct level and lock the ERP limit; stand up a
> vendor-master change log to close the gap before year-end audit.

## Related
- `three-way-match` / `segregation-of-duties` — specific controls this review tests.
- `audit-prep-pack` — where these results land in the audit file.
- `fraud-detection` — exceptions that pattern into potential fraud.
