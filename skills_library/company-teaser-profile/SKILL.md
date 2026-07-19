---
name: company-teaser-profile
when: on_intent
description: Build a condensed one-to-two-page company profile or blind teaser for a pitch book — business overview, financial snapshot, and investment highlights — used in M&A origination and coverage to market a target or advise a client.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "make a teaser / blind profile / one-pager on <company> /
  add a company profile to the pitch book / draft an IM summary". Needs a company's business
  description and headline financials (from `filings-research` or a data room). Produces a
  tight, deck-ready profile — anonymized if a blind teaser is requested.
---

# company-teaser-profile

A teaser has one job: make a busy principal want the next meeting. This skill compresses a company into the few facts that matter — what it does, how big it is, why it's attractive — in pitch-book form, with every number sourced and (for a blind teaser) the identity masked.

## The method

1. **Business overview.** 3-4 lines: what the company sells, to whom, where, and its edge (scale, licence, brand, network). Plain language, no filler.
2. **Financial snapshot.** Revenue, growth %, gross margin, EBITDA / EBITDA margin for the last 2-3 years, plus one forward figure if credibly available. Cite each.
3. **Investment highlights.** 3-5 bullets a buyer would pay for — market position, growth runway, margin quality, defensibility, management. Each must rest on a real number or fact, not adjectives.
4. **Snapshot facts.** Founded, HQ, employees, ownership, sector — the at-a-glance box.
5. **Blind mode (if asked).** Replace the name and any identifying detail with a codename ("Project Teak") and generalize specifics (exact locations → "Lower Myanmar"), while keeping financials intact.

## Interpretation rules (guardrails)

- **Real numbers only.** Every financial carries a source; state the currency and as-of period.
- **Never fabricate a highlight.** No number to back a claim → the claim is cut. Fewer true highlights beat padded ones.
- **State the as-of date** on the financial snapshot; a teaser with stale figures misleads.
- **Blind means blind.** In blind mode, nothing (name, exact HQ, flagship contract) may let a reader re-identify the target.
- **Flag gaps.** Missing a forward figure or a margin → say "n/a", don't estimate silently.

## Output shape

- Hand off to `deck-pro` — a 1-2 slide teaser: header + overview · financial snapshot chart/table · highlights · snapshot box.
- For a text one-pager instead, hand off to `pdf-report`.

## Worked example

> **Project Teak — blind teaser (Lower Myanmar F&B distributor).**
> - **Business:** Leading independent distributor of packaged foods across ~4,000 outlets in Lower Myanmar; exclusive rights to 6 regional brands.
> - **Financials:** Revenue MMK 42B (FY24, 3-yr CAGR 14%) · gross margin 19% · EBITDA MMK 3.8B / 9% [company mgmt accounts, FY24].
> - **Highlights:** #1 regional coverage (4,000 outlets) · exclusive brand book · 14% CAGR · asset-light.
> - **Snapshot:** Founded 2009 · HQ Lower Myanmar · ~600 staff · founder-owned.

## Related

- `filings-research` (skill) — sources the financials and market context the teaser condenses.
- `due-diligence-pack` (skill) — the full workbook behind a teaser once a buyer engages.
- `initiating-coverage` (skill) — the long-form report a teaser previews.
