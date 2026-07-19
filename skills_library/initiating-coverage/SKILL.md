---
name: initiating-coverage
when: on_intent
description: Produce a full initiation-of-coverage report on a company — industry analysis, investment thesis, valuation (via `dcf-valuation` + `comparable-companies`), and a rating with a 12-month price target. The long-form M&A/coverage research document that opens a name.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "initiate coverage on <company> / write an initiation report /
  full research report with a rating and price target / start covering <name>". Needs the
  company's financials + market data (from `filings-research`) and calls `dcf-valuation` and
  `comparable-companies` for the valuation. Produces a structured initiation report with a
  rating and 12-month target.
---

# initiating-coverage

Opening coverage is a house's first public call on a name — it must argue a view and defend a number. This skill assembles the full report: the industry backdrop, the thesis, a triangulated valuation, and a rating with a 12-month price target that the reader can trace from assumption to conclusion.

## The method

1. **Industry analysis.** Market size and growth, structure and competitive dynamics, regulation, and where this company sits (share, position, moat). Cite market figures.
2. **Investment thesis.** The 3-5 pillars of the call — what the market misprices and why it re-rates. Each pillar tied to a driver and a number, with the key risks stated against it.
3. **Financial model.** Forward revenue, margin, and earnings path with explicit assumptions; label each as company-guided, house estimate, or consensus.
4. **Valuation — triangulate.** Call `dcf-valuation` (intrinsic, WACC + terminal) AND `comparable-companies` (peer multiples). Reconcile the two into a valuation range; state which anchors the target and why.
5. **Rating + price target.** Set Buy / Hold / Sell and a 12-month target from the valuation range, with the implied upside/downside and the scenario (bull/base/bear) it rests on.

## Interpretation rules (guardrails)

- **Real numbers only.** Every market stat, financial, and multiple carries a citation; state as-of dates and currency.
- **Never fabricate.** Missing a peer multiple or a forward figure → mark it estimate/n-a; don't invent to complete the table.
- **The target must be derivable.** A reader must reconstruct the price target from the DCF/comps inputs shown — no unexplained number.
- **State the confidence and the swing factors.** Name the assumptions that would flip the rating.
- **Separate fact from estimate** everywhere — guided vs house vs consensus is always labelled.

## Output shape

- Hand off to `pdf-report` — the initiation: Summary + Rating box · Industry · Thesis · Financials · Valuation (DCF + comps) · Risks.
- Reuse the valuation tabs from `dcf-valuation` and `comparable-companies`; the summary box can go through `executive-summary-generator`.

## Worked example

> **Initiating: "City Holdings Retail" — BUY, 12-mo target MMK 1,450 (+22%).**
> - **Industry:** Myanmar modern-grocery retail growing ~13%/yr off ~8% penetration [market data, FY24]; company is #2 by store count.
> - **Thesis:** (1) store rollout 40→65 by FY26 · (2) private-label lifts gross margin 19%→22% · (3) mispriced vs regional peers.
> - **Valuation:** `dcf-valuation` MMK 1,510 (WACC 14%, TGR 4%); `comparable-companies` 8.5x EV/EBITDA → MMK 1,390. Range 1,390-1,510, target 1,450 (comps-anchored, DCF-supported).
> - **Rating:** BUY; base +22%, bull +38% (margin hits 23%), bear −9% (rollout slips).

## Related

- `dcf-valuation` (skill) — the intrinsic valuation this report calls.
- `comparable-companies` (skill) — the peer-multiple valuation this report calls.
- `filings-research` (skill) — sources the financials, multiples, and market data.
