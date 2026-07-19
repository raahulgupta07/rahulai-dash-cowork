---
name: investor-deck
when: on_intent
description: Build the City Holdings group investor presentation for investor relations / capital markets — highlights, financials, guidance and the equity story — the deck management takes to investors, lenders and prospective partners. Real numbers only, MMK, period-stated, guidance flagged.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "prepare the investor deck / IR presentation / results roadshow deck /
  earnings presentation / pitch to investors / capital-markets slides". Data needed: group results with
  history and guidance, segment performance, capital structure, growth pipeline. Output: a structured
  investor presentation (highlights → financials → segments → strategy → guidance), ready for deck-pro.
---

# investor-deck

The investor deck is the group's external face to capital markets — it must present the results honestly,
frame the equity story and give guidance investors can hold management to. This skill assembles the City
Holdings group presentation: the same numbers that go to the board, recut for an external audience with the
strategy and outlook that justify the valuation. At group level it tells one story across the operating
companies while being scrupulously accurate on every figure disclosed.

## The method

1. **Highlights page.** 4–6 headline metrics: group revenue, EBITDA and margin, net profit, free cash flow,
   net debit/leverage — each with the growth % vs prior year. Lead with the bottom line.
2. **Financial review.** Multi-period P&L and cash trend (3–5 years where available), EBITDA margin bridge,
   and the balance-sheet/leverage summary. Charts, not walls of numbers.
3. **Segment story.** Per operating company: revenue, margin, growth and the strategic angle (share gains,
   new principals, footprint). Cite each segment's actual numbers.
4. **Strategy & pipeline.** The growth levers — capex projects, new markets, M&A — with expected returns
   framed as targets, not promises.
5. **Guidance.** Forward revenue/EBITDA range and the assumptions behind it (FX, demand, input costs),
   clearly labelled as guidance/forward-looking.

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated** — external figures must match the statutory/board numbers exactly.
- **Guidance is flagged as forward-looking** and tied to stated assumptions; never present a target as fact.
- **Narrative must cite the actual numbers** — the story is built on the results, not around them.
- **Never fabricate a metric or a comparison** to flatter the story; disclose the downside movers too.
- **Consistency across surfaces** — the deck can't show a different EBITDA than the board pack.

## Output shape

- **Highlights slide** — headline metrics with growth %.
- **Financial-review slides** — multi-year trend + margin bridge + leverage.
- **Segment slides** — one per operating company, number-led.
- **Strategy + guidance** — growth levers and the labelled forward range.
- Hand off to `deck-pro` (the built investor deck); backing tables via `excel-workbook`.

## Worked example

> **City Holdings — Investor Presentation highlights, FY26, MMK:**
> Revenue **412.6bn (+8.6%)** · EBITDA **61.9bn**, margin **15.0%** · Net profit **31.4bn (+2.9%)** ·
> Free cash flow **34.8bn** · Net debt **88.4bn (1.4× EBITDA)**.
> Story: "Distribution now 28% of group revenue after +11% growth on new FMCG mandates; Retail is repositioning
> around footfall recovery." **Guidance (forward-looking):** FY27 revenue 440–460bn, EBITDA margin 15–16%,
> assuming a stable-to-weaker kyat and mid-single-digit consumer demand. Message to investors: cash-generative
> group, deleveraging optionality, distribution the growth engine.

## Related

- `board-pack` (skill) — the internal cut of the same group results.
- `shareholder-return` (skill) — the TSR/ROE/EPS value-creation slides.
- `capital-structure` (skill) — the leverage and financing detail behind the balance-sheet slide.
