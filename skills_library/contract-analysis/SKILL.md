---
name: contract-analysis
when: on_intent
description: Extract and analyse the key commercial and legal terms of City Holdings' contracts — parties, value, term, renewal, risk clauses (indemnity, liability cap, termination, exclusivity, change-of-control) — and surface what needs legal attention. Pick this for "what does this contract say", "review these terms", "any risky clauses", or "what's our exposure on this agreement".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks to read, summarise or risk-scan a contract or a portfolio of contracts —
  leases, supplier/vendor agreements, distribution or service contracts. Needs the contract text or a
  contracts register (party, value, dates, clause flags). Produces a term sheet + a clause risk read
  (which clauses are unusual/onerous, missing, or expiring) — an analysis for legal review, not a legal opinion.
---

# contract-analysis

A contract's risk lives in a handful of clauses that no one reads until they bite — an uncapped
indemnity, an auto-renew that already fired, a change-of-control that a pending sale trips. This skill
pulls the key terms of City Holdings' agreements into one comparable shape and flags the clauses that a
lawyer should look at, so a 60-page supplier contract becomes "value 2.4bn MMK, auto-renews in 40 days,
liability uncapped — flag for legal".

## The method
1. **Identify the contract** — type (lease / supply / distribution / service / licence), parties, and the
   governing entity within City Holdings. State which document/register row you're reading.
2. **Extract the term sheet** — counterparty, contract value (MMK), effective date, term length, expiry
   date, renewal mechanism (auto vs notice), notice period, and payment terms. Real values only.
3. **Scan the risk clauses** — indemnity, limitation/cap of liability, termination (for cause / for
   convenience / notice), exclusivity, change-of-control, governing law, dispute resolution, penalty/LD.
   Flag any that are **unusual, onerous, one-sided, or missing** vs a normal agreement of that type.
4. **Score each flag** — HIGH (uncapped liability, missing termination right, auto-renew inside its notice
   window), MEDIUM (short notice, broad exclusivity), LOW (standard but worth noting).
5. **Renewal / expiry check** — compute days-to-expiry and days-to-renewal-notice; a notice window closing
   inside the lead time (default 90 days) is itself a HIGH flag (silent auto-renew).

## Interpretation rules (guardrails)
- Real clauses, numbers and dates only — quote or cite the source; **never fabricate a clause, a value or
  an expiry date**. If a term isn't in the document, say "not found", don't infer it.
- State the **as-of date** and which document version you read; contracts get amended.
- This is **analysis to support legal review, NOT legal advice** — every HIGH flag is "flag for legal",
  not a conclusion on enforceability or a recommendation to sign.
- Currency is **MMK**; convert only if the contract itself is in another currency and say the rate/date.
- Handle counterparty and pricing detail as **confidential**; don't expose it beyond the requester's scope.

## Output shape
- **Term sheet:** one row/card per contract — counterparty, value MMK, term, expiry, renewal, notice.
- **Clause risk read:** each flagged clause → severity + the plain-language reason + "flag for legal".
- **So-what:** the 1–3 clauses that actually need action now (expiring notice window, uncapped liability).
- Hand off to `pdf-report` (a review memo) / `excel-workbook` (a clause matrix) / `dashboard-pro`.

## Worked example
> **"Review the Yangon DC lease and the top 3 supplier contracts."** Yangon DC lease: 1.8bn MMK/yr, term
> expires 2026-11-30, **auto-renews 5 years unless 90-day notice** — today is 2026-09-05, notice window
> closes in ~2 weeks (**HIGH — silent 5-yr renewal imminent**). Supplier A: liability **uncapped** +
> exclusivity 3 yrs (HIGH + MEDIUM). Suppliers B/C: standard, capped at fees. **Finding + action:** escalate
> the lease notice decision to legal/property THIS week; ask legal to negotiate a liability cap into
> Supplier A before the next renewal. Analysis only — not legal advice.

## Related
- `contract-lifecycle` — the status/renewal/expiry pipeline these contracts sit in.
- `obligation-tracking` — the deliverables and deadlines these clauses create.
- `lease-expiry` / `covenant-compliance` — property-lease and debt-covenant siblings.
