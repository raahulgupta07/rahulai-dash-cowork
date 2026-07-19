---
name: segregation-of-duties
when: on_intent
description: Detect segregation-of-duties (SoD) conflicts in City Holdings' procure-to-pay flow — the same user creating, approving and paying, or holding toxic role combinations — and rank them by risk. Pick this for "SoD conflicts", "who can create and approve", "does one person control the whole payment", or "segregation of duties review".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about segregation of duties, toxic role combinations, or one user
  controlling multiple steps of a transaction (create + approve + pay, vendor-setup + payment). Needs
  transactions or user-role assignments showing who created / approved / paid / set up the vendor,
  keyed to user. Produces a ranked list of SoD conflicts with the users, the transactions, and MMK
  exposure — a control-design and access-risk finding.
---

# segregation-of-duties

The oldest control there is: no single person should both create a payment and approve it, or set up a
vendor and pay it. When those duties collapse onto one user, nothing stops an error or a theft. This
skill applies City Holdings' SoD conflict matrix to actual transactions (and, where available, role
grants) and ranks who can — or did — run a transaction end-to-end alone.

## The method
1. **Define the conflict matrix** — the toxic pairs/triples in procure-to-pay:
   - creator = approver (self-approval)
   - approver = payer, or creator = payer
   - **creator = approver = payer** (full control — highest risk)
   - vendor-master setup = payer/approver (enables ghost vendors → `fraud-detection`)
2. **Test actuals (occurred conflicts):** per transaction, compare the user on each step; flag any that
   violate the matrix — a conflict that *actually happened*, with the MMK at stake.
3. **Test access (potential conflicts):** from role/permission grants, find users who *hold* conflicting
   duties even if not yet exercised — the latent risk.
4. **Rank by risk** = conflict severity (full-control > single pair) × MMK exposure × frequency; cluster
   by user.
5. **Compensating controls:** note where a conflict exists but a mitigating control (e.g. after-the-fact
   review, dual approval above a limit) reduces it — a mitigated conflict is lower risk than a bare one.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period and whether testing actuals, access, or both.
- Report conflicts as **FINDINGS, not accusations** — holding conflicting access, or self-approving a
  small routine payment, is a control weakness to fix, not evidence of fraud.
- **Separate occurred conflicts from potential (access-only)** — an exercised full-control payment
  outranks a latent grant; label which.
- **Rank by risk, not count** — one creator=approver=payer on a 500M payment ≫ 100 self-approvals of
  petty cash.
- Credit **compensating controls** where they exist; don't flag a conflict as unmitigated if a real
  mitigating control covers it.
- Never fabricate a role assignment; if a step's user is unknown, note the conflict couldn't be tested.

## Output shape
- **Conflict register:** user × conflict type × occurred/potential × transactions/roles × MMK exposure ×
  compensating control × risk rank.
- **KPIs:** # occurred conflicts + MMK, # users with full-control access, # potential conflicts, #
  mitigated.
- **So-what:** the top users/roles to remediate (revoke a duty, add an approver) first.
- Hand off to `pdf-report` (SoD memo) / `excel-workbook` / `internal-controls-review`.

## Worked example
> **"Do we have SoD conflicts in payments?"** One City Express AP user **created, approved AND paid** 14
> invoices totalling **310M MMK** last quarter — occurred full-control conflict, top risk, no
> compensating review. Access testing found **6 more users** who *could* create-and-approve but haven't.
> A vendor-setup clerk also holds payment-release access (ghost-vendor risk → `fraud-detection`).
> **Finding + action:** re-approve the 14 payments independently and remove pay rights from the AP
> creator; strip the conflicting grants from the 6 users; split vendor-setup from payment release.

## Related
- `internal-controls-review` — SoD is a key control this review tests.
- `fraud-detection` — self-approval and vendor-setup conflicts that enable fraud.
- `journal-anomaly` — preparer = approver conflicts on journal entries.
