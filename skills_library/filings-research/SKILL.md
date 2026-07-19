---
name: filings-research
when: on_intent
description: Autonomously pull external filings and market data (via web / market-data connector), extract financials and valuation multiples, and keep every figure cited — the sourcing engine that feeds every other M&A research and document skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "pull <company>'s filings / find the latest financials / get
  comps and multiples / research <name> online / what does the market say about <sector>". Also
  runs UPSTREAM of the finance skills when they need external data the data room lacks. Needs a
  company or sector name + web/market-data access. Produces a cited financials-and-multiples pack
  the other skills consume.
---

# filings-research

Every finance skill is only as trustworthy as its sources. This skill goes out to public filings and market-data feeds, pulls the financials and multiples the deal needs, and hands them back with a citation on every single number — so nothing downstream rests on an unsourced figure.

## The method

1. **Scope the pull.** Fix the company/sector, the periods, and the exact metrics needed (revenue, margin, EBITDA, net debt, EV, multiples, share price). Know what the caller will do with it.
2. **Locate primary sources.** Prefer the filing itself (annual/interim report, prospectus, exchange disclosure) over secondary summaries; capture source name, document, date, and URL/reference.
3. **Extract financials.** Pull the requested line items per period into a clean table; note the reporting standard and currency; convert only when asked and show the rate.
4. **Extract multiples.** Compute or capture EV/EBITDA, EV/Sales, P/E for the company and each peer; record the price/market-cap date the multiple is struck on.
5. **Assemble the cited pack.** One table per metric family, each row carrying its source; a short list of gaps where a figure could not be sourced.

## Interpretation rules (guardrails)

- **Every external figure carries a citation.** Source + document + date + reference — no number ships bare. This is the skill's whole point.
- **Never fabricate or fill.** A metric not found is "not available" with the gap logged; never estimate to complete a row, and never blend an unsourced number in.
- **Primary over secondary.** When sources disagree, prefer the filing and flag the discrepancy rather than picking silently.
- **State the as-of date** on every price, multiple, and financial — a multiple is meaningless without the date it was struck.
- **Note currency and reporting standard**; don't compare figures across bases without saying so.

## Output shape

- Hand off to `excel-workbook` — a cited data pack: Financials · Multiples · Peer Set · Source Index.
- Feeds directly into `initiating-coverage`, `earnings-analysis`, `company-teaser-profile`, `due-diligence-pack`, `dcf-valuation`, and `comparable-companies` as their sourced-data layer.

## Worked example

> **Pull: "Regional Cement Co" + 4 SE-Asia peers, EV/EBITDA + revenue.**
> - **Financials:** Revenue USD 310M (FY24), EBITDA USD 62M / 20% [Annual Report FY24, p.31; filed 2025-03-14].
> - **Multiples:** EV/EBITDA 6.8x (price as of 2026-07-10); peer median 7.4x across 4 comps [exchange data + each peer FY24 report].
> - **Gaps:** Peer #3 FY24 EBITDA not yet filed → FY23 used, flagged; net debt for target not disclosed in interim → "n/a".
> - Every row in the pack links to its source; downstream skills inherit the citations.

## Related

- `comparable-companies` (skill) — consumes this peer-multiple pack.
- `dcf-valuation` (skill) — consumes these financials and market inputs.
- `initiating-coverage` (skill) — the report this sourcing layer ultimately feeds.
