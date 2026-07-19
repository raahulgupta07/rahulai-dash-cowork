---
name: dividend-analysis
when: on_intent
description: Assess City Holdings group dividend capacity for investor relations / capital markets — payout ratio, dividend cover, distributable reserves and affordability — the analysis the board uses to set the dividend. Real numbers only, MMK, period-stated, distributable reserves tested.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about "dividend capacity / payout ratio / dividend cover / can we afford
  the dividend / distributable reserves / how much can we pay out". Data needed: net profit, retained
  earnings / distributable reserves, free cash flow, leverage and covenant terms. Output: a dividend
  capacity analysis (payout, cover, reserves, affordability) for the board and IR.
---

# dividend-analysis

The dividend is the board's signal to shareholders and a hard call on the group's cash. This skill tests how
much City Holdings can distribute: the payout ratio, the cover, whether distributable reserves are legally
sufficient, and whether the cash and leverage position can actually afford it. At group level it must
separate consolidated profit from what the parent can legally pay — dividends flow up from subsidiaries, and
only the parent's distributable reserves back the shareholder dividend.

## The method

1. **Payout ratio.** payout = dividend / net income. State current and proposed; compare to policy (e.g.
   30–40% target) and peers.
2. **Dividend cover.** cover = net income / dividend (= 1 / payout); and cash cover = free cash flow /
   dividend. Cover < 1 means paying out of reserves/borrowing — flag it.
3. **Distributable reserves.** Test the PARENT's distributable (realised) retained earnings ≥ proposed
   dividend — a legal constraint distinct from group profit. Show the reserve roll-forward.
4. **Affordability.** Post-dividend free cash flow, cash balance and leverage (net debt / EBITDA after the
   payout) against covenants — can the group fund capex, debt service AND the dividend?
5. **Recommendation.** The sustainable dividend given policy, cover, reserves and affordability — with the
   headroom or shortfall quantified.

## Interpretation rules (guardrails)

- **Real numbers only, MMK, period stated** — tie to net profit and the reserves ledger.
- **Distributable reserves are the parent's realised profits**, not consolidated retained earnings — test at
  the paying entity.
- **Cash cover matters as much as earnings cover** — a profit that isn't cash can't fund a dividend sustainably.
- **Never fabricate reserve or cash figures**; if the parent-only split is unavailable, flag it as required.
- **State the policy** the payout is judged against; flag forward affordability as an estimate.

## Output shape

- **Payout + cover table** — earnings cover and cash cover, vs policy.
- **Distributable-reserves test** — parent realised reserves vs proposed dividend, roll-forward.
- **Affordability check** — post-dividend FCF, cash, leverage vs covenant.
- **Recommendation** — sustainable dividend with headroom quantified.
- Hand off to `board-pack`/`pdf-report` (dividend paper) or `investor-deck` (payout slide); model via `excel-workbook`.

## Worked example

> **City Holdings — Dividend Capacity, FY26, MMK:**
> Net profit **31.4bn**; proposed dividend **11.0bn** → payout **35%** (policy 30–40% ✓), earnings cover
> **2.9×**, cash cover = FCF 34.8bn / 11.0bn = **3.2×** ✓. Parent distributable reserves **48.6bn** ≥ 11.0bn ✓.
> Post-dividend: cash 30.2bn, leverage rises only to **1.5× EBITDA** (covenant ≤ 3.0× ✓) after funding 14bn
> capex and 8bn debt service. **Recommendation:** 11.0bn dividend is sustainable with ~19bn of unused annual
> capacity; a special above ~19bn would start to erode the deleveraging path.

## Related

- `capital-structure` (skill) — the leverage/covenant constraints the payout must respect.
- `liquidity-forecast` (skill) — the cash runway backing affordability.
- `shareholder-return` (skill) — dividends as a component of total shareholder return.
