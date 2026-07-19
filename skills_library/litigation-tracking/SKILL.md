---
name: litigation-tracking
when: on_intent
description: Track City Holdings' active legal matters — disputes, claims, litigation and regulatory actions — by status, stage, financial exposure and reserve, and surface what's material or moving. Pick this for "what's our litigation exposure", "open legal matters", "case status", or "are our reserves adequate".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about legal matters, disputes, claims, case status, litigation exposure or
  reserves. Needs a matter/case log (matter, counterparty, status, stage, claimed amount, exposure estimate,
  reserve, next date, external counsel). Produces a matter portfolio with exposure vs reserve and a
  materiality read — a management view of the docket, NOT legal advice or a case strategy.
---

# litigation-tracking

Open legal matters are a portfolio of contingent liabilities, and the ones that hurt are the ones the
business forgets between hearings. This skill keeps City Holdings' disputes and claims in one register —
where each stands, how much is at stake, whether the reserve covers it, and what happens next — so
"we have some cases" becomes "11 open matters, 3.2bn MMK exposure, one under-reserved and going to
hearing next month".

## The method
1. **List each matter** — counterparty, matter type (contractual dispute, employment, tax, regulatory,
   IP), our role (claimant/defendant), and the responsible entity + external counsel.
2. **Set status and stage** — open / stayed / settled / closed, and stage pre-action → filed → discovery →
   hearing → judgment → appeal. Note the next key date.
3. **Quantify exposure** — claimed amount vs a realistic exposure estimate (best/expected/worst where
   available), all MMK. Keep claimed and estimated distinct — a claim is a number someone wrote, not the risk.
4. **Compare to reserve** — reserve held vs expected exposure; **under-reserved = expected exposure >
   reserve**, a HIGH flag. Note whether the matter is provided, disclosed-only, or unrecognised.
5. **Flag materiality + movement** — rank by exposure and by imminence of the next date; a material matter
   moving to hearing or newly filed is top-signal.

## Interpretation rules (guardrails)
- Real matters, amounts and dates only; **never fabricate an exposure figure, a reserve, or a case
  outcome**. An unquantified matter is "not estimated", not zero.
- **State the as-of date**; a docket changes weekly.
- This is a **management tracking view, NOT legal advice and NOT case strategy** — likelihood of success,
  provisioning treatment and settlement decisions are for legal/finance. Report status and exposure, don't
  predict verdicts.
- Litigation data is **privileged and highly confidential** — treat exposure estimates, strategy notes and
  counsel opinions with care; surface only to the requester's scope, never in a shared artifact by default.
- Currency **MMK**; keep claimed vs estimated vs reserved as three separate columns — never blur them.

## Output shape
- **Matter portfolio:** each matter → counterparty, type, stage, next date, claimed MMK, estimated exposure
  MMK, reserve MMK, status.
- **Exposure summary:** total estimated exposure vs total reserve; the under-reserved and material matters.
- **So-what:** the 1–3 matters that need attention now (hearing imminent, under-reserved, newly material).
- Hand off to `pdf-report` (a confidential litigation memo) / `excel-workbook` / `dashboard-pro`.

## Worked example
> **"Where does our litigation exposure stand?"** 11 open matters, **3.2bn MMK estimated exposure** vs
> **2.4bn MMK reserved**. Material: a supplier breach claim, estimated **1.1bn MMK, reserved 0.4bn**
> (**HIGH — under-reserved**), going to **hearing in 5 weeks**; a tax matter in discovery (0.9bn, provided).
> Two employment claims unquantified. **Finding + action:** flag the supplier matter to legal + finance to
> revisit the reserve before the hearing, and get estimates on the two unquantified claims. Tracking view
> only — not legal advice; provisioning and strategy remain legal/finance calls.

## Related
- `risk-register` — where a live legal matter registers as an enterprise risk.
- `regulatory-compliance` — regulatory actions that become tracked matters.
- `disclosure-notes` — the contingent-liability disclosure these figures feed.
