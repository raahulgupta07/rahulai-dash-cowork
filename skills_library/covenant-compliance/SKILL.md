---
name: covenant-compliance
when: on_intent
description: Track City Holdings' loan covenants — leverage, interest-coverage, DSCR and current-ratio vs their contractual thresholds, with headroom and breach-risk flags per facility. Treasury/cash tool. Pick this when someone asks "are we compliant with our covenants", "leverage vs threshold", "covenant headroom", "DSCR", or "are we at risk of breach".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about loan covenant compliance / leverage or coverage ratios vs thresholds /
  covenant headroom / DSCR / breach risk, for a facility, entity, or the group. Needs net debt, EBITDA,
  interest, debt service, and current assets/liabilities plus the covenant definitions and limits (MMK).
  Produces each covenant ratio vs its threshold, headroom, and a compliant / at-risk / breach flag.
---

# covenant-compliance

A covenant breach can make debt immediately repayable — a liquidity event triggered by a ratio, not a
missed payment. City Holdings' loan agreements set maintenance tests (leverage caps, minimum coverage) that
must hold every measurement date. This skill computes each covenant exactly as the agreement defines it,
measures headroom to the limit, and flags the ones trending toward a breach while there is still room to act.

## The method
1. **Leverage.** `Net debt / EBITDA = (total debt − cash) / EBITDA` (trailing 12 months). Tested against a
   cap (e.g. ≤ 3.0×). Use the agreement's EBITDA definition (often adjusted), not book EBIT.
2. **Interest coverage.** `EBITDA / Interest expense` (or EBIT/Interest). Tested against a floor (e.g. ≥ 3.0×).
3. **Debt-service coverage (DSCR).** `EBITDA / (interest + scheduled principal)` — the cash-service test;
   more binding than interest cover when principal amortises.
4. **Liquidity/gearing tests.** `Current ratio = current assets / current liabilities` (floor, e.g. ≥ 1.2×);
   `Gearing = debt / equity` (cap). Include any minimum-tangible-net-worth test if the agreement has one.
5. **Headroom.** For each covenant, `Headroom = actual − threshold` (signed to the right side of the limit),
   plus the % swing in the driver that would breach it (e.g. "EBITDA could fall 18% before leverage breaches").
6. **Flag & forecast** — compliant / at-risk (thin headroom) / breach; roll the ratios on projected EBITDA
   and debt to spot a *future* breach, not just today's.

## Interpretation rules (guardrails)
- Real numbers only, at the contractual measurement date; state the period and which facility's covenants.
- **Use the agreement's definitions** — covenant EBITDA/net-debt often differ from statutory figures
  (adjustments, exclusions); state which definition and any adjustment applied. This is analysis, not legal
  advice — confirm exact wording with the loan agreement and counsel.
- Headroom in **both ratio terms and driver terms** — "0.4× of headroom" plus "EBITDA can fall X% before breach".
- Currency = MMK; convert FX debt at a stated rate and note that a rate move alone can shift leverage.
- **A tight test is the binding one** — report the covenant with the least headroom as the group's real constraint.
- Never fabricate an EBITDA, debt, or threshold to show compliance; a real breach or near-breach is the finding.

## Output shape
- A covenant table: covenant × (definition, actual, threshold, headroom, status) per facility + group.
- KPI tiles: leverage, interest cover, DSCR, current ratio — each with its limit and a RED/AMBER/GREEN flag.
- A headroom bar (distance to each threshold); a small trend of the binding ratio vs its limit.
- For a file, hand off to `excel-workbook` (covenant certificate model) or `pdf-report`.

## Worked example
> **"Are we safe on our covenants this quarter?"** Group net debt 22bn / trailing EBITDA 8.1bn = 2.7×
> leverage vs a 3.0× cap → 0.3× headroom (EBITDA could fall ~11% before breach). Interest cover 4.9× vs
> ≥3.0× (comfortable); but DSCR = 8.1 / (1.7 interest + 3.0 principal) = 1.72× vs a ≥1.5× floor → only 0.22×
> headroom, the binding test. **Decision:** DSCR, not leverage, is the constraint — the upcoming principal
> amortisation is the pressure; hold EBITDA and consider refinancing to a longer amortisation to widen DSCR
> headroom. Confirm exact covenant definitions against the agreement.

## Related
- `debt-schedule` — supplies net debt, interest, and scheduled principal for the ratios.
- `pnl-consolidation` — the EBITDA basis these coverage tests divide by.
- `liquidity-forecast` — a breach is a liquidity event; model the funding need if a test tightens.
