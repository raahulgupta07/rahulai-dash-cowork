---
name: mda-narrative
when: on_intent
description: Write the Management Discussion & Analysis narrative for the City Holdings group reporting/board cycle — turning the consolidated numbers into drivers, risks and outlook in the CFO's voice. Every claim cites the actual MMK figure; no fabricated colour.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "write the MD&A / management commentary / results narrative /
  discussion and analysis / explain the results in words". Data needed: consolidated P&L and cash with
  budget/prior-year comparatives and segment splits. Output: a structured written MD&A (overview,
  drivers, segment review, liquidity, risks, outlook) for the annual report or board pack.
---

# mda-narrative

The MD&A is where management explains, in words, what the numbers did and why — bridging the statutory
statements and the reader's judgement. This skill writes the City Holdings group narrative: it reads the
consolidated results and segment data, then explains the movement, the driver behind it and the forward
view. At group level it must tie the story across operating companies into one coherent management voice.

## The method

1. **Results overview.** Open with the headline: group revenue, EBITDA, net profit — each vs prior year and
   budget, MMK and %. Growth % = (current − prior) / prior. One paragraph, bottom-line-first.
2. **Driver analysis.** Decompose each material movement into volume / price / mix / cost / FX. Name which
   operating company drove it. "Revenue +8.6% = +5% volume, +4% price, −0.4% FX."
3. **Segment review.** One short paragraph per reportable segment — its revenue, margin, and the one thing
   that changed. Cite the segment's actual numbers.
4. **Liquidity & capital.** Operating cash flow, free cash flow (OCF − capex), net debt and leverage
   (net debt / EBITDA); comment on cash conversion and any refinancing.
5. **Risks & outlook.** The 3–4 risks that move the forecast (FX, input costs, demand, regulation) and the
   forward guidance vs budget — quantified where possible, honestly hedged where not.

## Interpretation rules (guardrails)

- **Narrative must cite the actual numbers** — every "grew / fell / improved" carries its MMK and %.
- **Real numbers only, MMK, period stated**; a driver figure must reconcile to the total movement.
- **Explain, don't restate** — "EBITDA margin fell 80bps to 15.0% as imported COGS rose with the kyat",
  not "EBITDA margin was 15.0%".
- **Never invent qualitative colour** (no "strong customer enthusiasm") that isn't in the data; flag any
  forward statement as an estimate.
- **Balance the story** — disclose the downside movers, not only the favourable ones.

## Output shape

- **Overview paragraph** — headline results, number-led.
- **Drivers** — volume/price/mix/cost/FX decomposition, per major mover.
- **Segment paragraphs** — one per reportable segment.
- **Liquidity + outlook** — cash, leverage, quantified forward view and risks.
- Hand off to `pdf-report` (annual report MD&A section) or `deck-pro` (board narrative slides).

## Worked example

> **City Holdings — MD&A (extract), FY26, MMK:**
> "Group revenue rose **8.6% to 412.6bn** (PY 380.1bn), of which ~5pts was volume and ~4pts price, partly
> offset by a 0.4pt FX drag. **EBITDA of 61.9bn** was up 3.1% but margin eased **80bps to 15.0%** as a
> weaker kyat lifted imported cost of sales in the Consumer segment. Distribution led growth (+11%,
> +9.2bn) on a new FMCG principal; Retail revenue was flat as footfall fell 12% at three Yangon malls.
> Free cash flow of **34.8bn** funded capex with net debt broadly stable at 88.4bn (**1.4× EBITDA**).
> The principal risk to the FY outlook remains kyat volatility on imported inputs."

## Related

- `board-pack` (skill) — supplies the consolidated numbers this narrates.
- `margin-bridge` (skill) — the volume/price/mix decomposition behind the driver section.
- `disclosure-notes` (skill) — the notes the MD&A cross-references.
