---
name: methodology-checker
when: on_intent
description: Audit a produced M&A/valuation model for correctness — balance-sheet balances, cash-flow ties, no circular refs or #REF errors, WACC in range, terminal g < WACC, and sign checks. Returns a pass/fail verdict with a list of issues, before anyone trusts the number.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "check this model / audit the DCF / does this balance / sanity-check the
  valuation / is the LBO right / review before we present". Also run automatically as the last step
  after any valuation skill produces a model. Needs the model's structure and outputs. Produces a
  pass/fail scorecard with each failed check, its location, and severity — not just "looks fine".
---

# methodology-checker

Every deal number is presented to a board, a lender, or a seller — so before it leaves the building, it gets audited. This skill is the checker: it runs a fixed battery of correctness tests over a produced valuation model (DCF, comps, accretion, pro-forma, LBO, scenario) and returns a pass/fail verdict with the specific broken checks. It doesn't re-value anything; it verifies the model is internally consistent, free of formula errors, and inside sane bounds. The gate between "we built a model" and "we trust the model."

## The method

1. **Balance-sheet balance:** `assets = liabilities + equity` in every period. Any period off by more than rounding = FAIL (points to a missing plug or a broken sources & uses).
2. **Cash-flow ties:** ending cash on the cash-flow statement = cash on the balance sheet; `beginning + net change = ending` each period. Debt schedule ending balance ties to the balance-sheet debt.
3. **No circular / broken references:** no unintended circularity (interest→cash→interest without an iterative toggle or a copy-paste break), no `#REF!` / `#DIV/0!` / `#VALUE!` / `NaN` cells.
4. **WACC in range:** `0% < WACC ≤ 30%` (outside → almost certainly a component error, e.g. a 300% cost of equity from a bad β). Check `Ke ≥ Rf` and `Kd ≥ Rf`.
5. **Terminal discipline:** `terminal g < WACC` (else Gordon TV is negative/infinite) AND `terminal g ≤ long-run nominal GDP` (~2–5%). Implied exit multiple from a Gordon TV is sane (not 40×).
6. **Sign checks:** goodwill ≥ 0 (negative = bargain purchase, flag); sponsor equity > 0; debt balance ≥ 0 in every period; CapEx and ΔNWC signed as uses; probabilities in a scenario sum to 1.0; discount factors monotonically decreasing and ∈ (0,1].
7. **Reasonableness / cross-tie:** DCF, comps, and precedents fall in an overlapping range (precedents ≥ comps by a control premium); IRR ties to the exit/entry cash flows (`MOIC^(1/n)−1` reconciles the single-flow case); accretion math ties to PF EPS.
8. **Verdict:** roll every check into PASS (all clear) / FAIL (≥1 critical) with a severity per issue (CRITICAL: balance breaks, `g ≥ WACC`, #REF; HIGH: out-of-range WACC, sign error; MEDIUM: reasonableness/cross-tie drift).

## Interpretation rules (guardrails)

- **Report location + severity, not just presence** — "BS off by 12 in Y3 (CRITICAL)" beats "something's wrong". Weight by impact: a balance break or `g ≥ WACC` outranks a slightly high WACC.
- **Fail closed on the fatal ones** — `g ≥ WACC`, an unbalanced balance sheet, or a live `#REF!` block the number from being presented; a MEDIUM reasonableness flag rides along as a caveat.
- **Terminal `g < WACC` is a hard gate** — it's the single most common fatal DCF error; check it first.
- **Don't re-value** — this audits consistency and bounds, it doesn't second-guess a reasonable assumption (that's `scenario-engine`'s job).
- **State what you couldn't check** (e.g. a hard-coded input with no source) rather than passing it silently.

## Output shape

- **Verdict line:** PASS / FAIL + the single worst issue.
- **Scorecard:** each of the check groups (balance / ties / references / WACC / terminal / signs / reasonableness) marked pass/fail with the offending cell/period + severity.
- **So-what:** which downstream output (per-share, IRR, accretion %) is unsafe until fixed.

## Worked example

> **Auditing a submitted DCF+LBO:**
> **FAIL — terminal g 11% ≥ WACC 10% (CRITICAL): Gordon TV is negative.**
> - balance ✓ · cash-flow ties ✓ · references ✓ (no #REF) · WACC ✓ (10%, in range) · **terminal ✗ (g 11% ≥ WACC 10%)** · signs ✗ (LBO debt goes to −45 in Y5 — over-sweep, HIGH) · reasonableness ✗ (DCF 8.80 sits *below* comps 10.30 with no reason, MEDIUM)
> - **So what:** the DCF per-share and the LBO IRR are both unsafe — fix the terminal `g` (< 10%) and floor the debt sweep at 0 before this goes in the memo.

## Related

- `dcf-valuation` / `lbo-model` / `pro-forma-consolidation` (skills) — the models this audits.
- `scenario-engine` (skill) — checks its probabilities sum to 1 and cases are coherent.
- `data-quality-audit` (skill) — the upstream data-trust gate; this is the model-trust gate.
