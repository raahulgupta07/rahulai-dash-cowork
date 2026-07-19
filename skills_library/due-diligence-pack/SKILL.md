---
name: due-diligence-pack
when: on_intent
description: Turn a target's data-room documents (contracts, financials, customer lists) into a structured due-diligence workbook — financial summary, contract terms, customer concentration, and a ranked red-flag register. The core M&A research deliverable for evaluating an acquisition target.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "run diligence / build a DD pack / review the data room /
  analyze the target's contracts and financials / what are the red flags on <target>". Needs
  the target's data-room documents (financial statements, key contracts, customer/revenue lists)
  plus any market figures from `filings-research`. Produces a multi-tab DD workbook.
---

# due-diligence-pack

An acquisition lives or dies on what the data room hides. This skill reads the target's contracts, financials, and customer data and assembles them into ONE structured diligence workbook a deal team can act on — every figure traced to a source document, every risk ranked, nothing smoothed over.

## The method

1. **Inventory the data room.** List every document received (type, date, party). Flag what a normal DD checklist expects but is MISSING (e.g. no audited FY-2 statements, no customer contracts) — gaps are findings.
2. **Financial summary.** Pull revenue, gross margin, EBITDA, net income, working capital, debt for each period available; compute YoY growth and margin trend. Cite the exact statement + page for every number.
3. **Contract terms.** Extract per key contract: counterparty, value, term/renewal, change-of-control clause, termination rights, exclusivity, governing law. Change-of-control triggers are deal-critical — surface them first.
4. **Customer concentration.** Rank customers by revenue; compute top-1, top-5, top-10 share. Concentration above ~20% in one customer is a flag; tie each to its contract's term and CoC clause.
5. **Red-flag register.** Consolidate every risk (financial, legal, commercial, missing-data) with severity HIGH/MEDIUM/LOW, the source, and the diligence follow-up it demands.

## Interpretation rules (guardrails)

- **Real numbers only.** Every figure carries a document citation (file + page/section). No figure without a source line.
- **Never fabricate.** A period, contract, or customer not in the data room is "not provided" — never inferred or filled.
- **Flag gaps as findings.** Missing audited financials or unsigned contracts go in the red-flag register, not into a blank cell.
- **State the as-of date.** Financials and customer lists are only as current as their document date; label each.
- **Round-trip totals.** Customer-list revenue should reconcile to the P&L; a mismatch is itself a red flag.

## Output shape

- Hand off to `excel-workbook` — the DD pack as tabs: Summary · Financials · Contracts · Customer Concentration · Red Flags · Source Index.
- For the deal-committee read-out, feed the red-flag register to `executive-summary-generator`.

## Worked example

> **Target: "Yangon Cold Logistics" data room (14 documents).**
> - **Financials:** Revenue MMK 8.2B (FY24, +11% YoY) · gross margin 34% (down from 38% FY23) · EBITDA MMK 1.1B [Audited FS FY24, p.4].
> - **Contracts:** 3 of 5 anchor cold-chain contracts carry a change-of-control termination right [Contract C-02 §12.3].
> - **Concentration:** Top customer = 31% of revenue, and it holds a CoC clause — HIGH flag.
> - **Red flags:** (1) HIGH customer 31% + CoC · (2) HIGH margin −4pts unexplained · (3) MEDIUM FY22 audited statements not provided.

## Related

- `filings-research` (skill) — pulls external market/comparable figures to sanity-check data-room financials.
- `earnings-analysis` (skill) — deeper quality-of-earnings read on the financial statements.
- `company-teaser-profile` (skill) — the condensed profile built once diligence clears.
