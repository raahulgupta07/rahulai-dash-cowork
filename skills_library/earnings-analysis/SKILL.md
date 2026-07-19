---
name: earnings-analysis
when: on_intent
description: Analyze a company's earnings/results release — YoY and QoQ moves, guidance vs actual, segment drivers, and quality of earnings — for M&A research and coverage. Turns a raw results filing into a structured read on what really drove the print.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "analyze <company>'s earnings / read the results / did they
  beat guidance / what drove the quarter / is this a quality beat". Needs the earnings release or
  financial statements (from `filings-research` or a data room) plus prior guidance. Produces a
  structured earnings read: growth bridge, guidance scorecard, segment drivers, QoE flags.
---

# earnings-analysis

A headline "beat" can hide a low-quality quarter. This skill takes an earnings release apart — measures the actual moves, checks them against what management promised, attributes the change to segments, and tests whether the earnings are real or borrowed from one-offs.

## The method

1. **Growth math.** Revenue, gross profit, operating income, EPS — YoY and QoQ, in absolute and %. Separate organic from FX/M&A/one-off effects where disclosed.
2. **Guidance vs actual.** Line up each guided metric against the print → beat / meet / miss + the gap. Then read the NEW guidance: raised, held, or cut, and by how much.
3. **Segment drivers.** Decompose the revenue/margin change by segment or geography; name the 2-3 segments that actually moved the number, not every line.
4. **Quality of earnings.** Test durability: one-time gains, tax-rate swings, capitalized costs, receivables/inventory growth outrunning revenue, cash conversion vs reported profit. Flag anything that flatters EPS without cash behind it.
5. **The verdict.** One call — quality beat / optical beat / clean miss / guided-down — with the evidence.

## Interpretation rules (guardrails)

- **Real numbers only.** Every growth figure and guidance comparison cites the release (statement + line); state the period and currency.
- **Never fabricate prior guidance.** If the prior guide isn't in hand, say so — a guidance scorecard without a sourced prior number is not built.
- **Separate signal from mix.** A beat driven by a one-off or FX is labelled as such; don't let it read as operating strength.
- **Cash is truth.** When reported profit and operating cash diverge, flag it — that's the core QoE tell.
- **State the as-of date** and whether figures are audited, reviewed, or preliminary.

## Output shape

- Hand off to `excel-workbook` — tabs: Growth Bridge · Guidance Scorecard · Segment Drivers · QoE Flags.
- For the investor/committee note, feed the verdict + drivers to `executive-summary-generator` or `pdf-report`.

## Worked example

> **Company: "City Beverages PLC" — Q4 FY24 results.**
> - **Growth:** Revenue +9% YoY (organic +5%, FX +4%); EPS +14% — but +6pts of that is a one-off land-sale gain [Q4 release, p.2].
> - **Guidance:** Revenue beat guide by 2%; margin MET; FY25 guide HELD (no raise despite the beat) — cautious signal.
> - **Segments:** Growth all from Distribution (+18%); Retail flat, Manufacturing −3%.
> - **QoE:** Receivables +21% vs revenue +9%; cash conversion 0.7x. **Verdict: optical beat** — strip the land gain and it's a meet with softening cash.

## Related

- `filings-research` (skill) — pulls the release, prior guidance, and consensus this reads against.
- `margin-bridge` (skill) — deeper decomposition of the margin move.
- `initiating-coverage` (skill) — where a run of earnings reads feeds the thesis.
