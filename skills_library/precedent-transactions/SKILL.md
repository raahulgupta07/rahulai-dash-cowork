---
name: precedent-transactions
when: on_intent
description: Precedent-transactions (M&A deal comps) valuation — apply multiples paid in past comparable acquisitions, which embed a control premium, to the target to derive an implied takeout value. Produces a deal-multiples table and an implied acquisition-value range.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "what have similar companies sold for / what's the takeout value /
  precedent deals / what premium do acquirers pay / M&A comps". Needs a set of past deals with
  announced price, target financials at announcement, and (ideally) the pre-announcement unaffected
  share price. Produces transaction multiples, implied control premium, and an implied deal value range.
---

# precedent-transactions

Value the target by what acquirers have actually paid to buy similar companies. You assemble past M&A deals in the same sector, compute the multiple each acquirer paid (EV/EBITDA, EV/Revenue) on the target's financials at announcement, and apply that to your target. Because these are whole-company control deals, the multiples already embed a control premium — which is exactly why they sit above trading comps and set the ceiling of the football field.

## The method

1. **Deal enterprise value:** `deal EV = offer equity value + target net debt + preferred + minority`, where `offer equity value = offer price per share × target shares` (or the announced equity consideration).
2. **Transaction multiples per deal:** `EV/EBITDA = deal EV / target LTM EBITDA` at announcement; likewise `EV/Revenue`. Use the target's financials as of the deal date, not today.
3. **Control premium per deal:** `premium % = (offer price − unaffected price) / unaffected price`, where the unaffected price is the target's share price ~1 day (or 30 days) before announcement, before leak-driven run-up.
4. **Summary stats:** min / 25th / **median** / 75th / max for each multiple and for the premium. Drop NM and distressed/outlier deals (note the exclusion).
5. **Apply to the target:** `implied EV = target EBITDA × median deal EV/EBITDA`.
6. **EV→equity:** `implied equity = implied EV − net debt − minority − preferred` → `per share = equity / diluted shares`.
7. **Premium cross-check:** `implied offer = current unaffected price × (1 + median premium)` should land near the multiple-derived per-share; reconcile if not.

## Interpretation rules (guardrails)

- **Recency and cycle matter.** A 2021 peak-market multiple overstates today's value — prefer deals within ~3–5 years and note the deal date for each.
- **Precedents > trading comps by a control premium** (typically ~20–40%). If your precedent range sits *below* your trading comps, something is wrong — investigate.
- **Same metric basis** — LTM-at-announcement for every deal; state currency.
- **Median, drop NM/distressed**, and disclose every excluded deal with a one-line reason.
- **Control premium is off the *unaffected* price**, never the leaked/run-up price — using the run-up price understates the premium.
- **Cite each deal's source** (announcement, filing) and flag any estimated consideration or synergy-inflated multiple.

## Output shape

- Hand off to `excel-workbook` — the deal table (date, acquirer/target, EV, multiples, premium) with the stats block.
- Hand off to `deck-pro` — the precedents bar on the football field (usually the top of the range).

## Worked example

> **Precedent deal EV/EBITDA:** 8.5, 9.2, 9.8, 10.5, 12.0 → median **9.8×**. Premiums paid: 22%, 28%, 31%, 35%, 41% → median **31%**.
> **Target LTM EBITDA = 150**, net debt = 200, shares = 100, unaffected price = 8.00.
> Implied EV = 150 × 9.8 = **1,470**. Equity = 1,470 − 200 = **1,270** → **12.70/share**.
> Premium cross-check: 8.00 × 1.31 = **10.48** — below the multiple-derived 12.70, so the target's EBITDA is richer than the premium alone implies; the memo reconciles both and reports **~10.50–12.70/share** as the takeout range (above the 9.70–11.65 trading-comps band, as expected).

## Related

- `comparable-companies` (skill) — the no-control-premium trading cross-check.
- `accretion-dilution` (skill) — tests whether the takeout price is affordable to the acquirer's EPS.
- `dcf-valuation` (skill) — intrinsic anchor for the football field.
