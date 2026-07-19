---
name: analysis-qa-checklist
description: Pre-delivery quality gate — run before sharing any result. Checks the number is reproducible, the query is correct, the definitions are governed, the assumptions are stated, nulls didn't win, and the so-what is clear. The final "would this survive scrutiny" pass.
version: 1
scope: org
category: Documents
when_to_use: >
  Run automatically before delivering a high-stakes, exported, or leadership-bound number.
  Trigger: "double-check this / is this ready / QA this / before I send it". The last gate
  between analysis and the audience.
---

# analysis-qa-checklist

Most embarrassing analytics errors are caught by a checklist, not by genius. This skill is
the pre-flight gate: a fixed list of the failure modes that produce a confident wrong
answer, run before anything ships.

## The method — the checklist

1. **Correctness.** Query validated (no fan-out, right grain, null-safe) — via
   `query-validation`.
2. **Definition.** Metric uses the governed definition (`resolve_metric`), not an ad-hoc
   formula.
3. **Data quality.** Source passed audit; nulls/dupes handled; a null didn't win a ranking.
4. **Assumptions.** The load-bearing ones are stated; the answer is robust to the minor ones.
5. **Reconciliation.** The number is consistent with any previously stated figure, or the
   difference is explained.
6. **Clarity.** The so-what is explicit; the caveats and as-of date are present.
7. **Scope.** No cross-org/data leak; audience-appropriate register.

## Interpretation rules (guardrails)

- **Gate, don't grade.** A CRITICAL fail (wrong grain, ungoverned definition, key dupes)
  STOPS delivery; a MEDIUM rides as a caveat.
- **Reproducible or hold.** If you can't restate how the number was made, don't ship it.
- **Consistency check is mandatory.** Contradicting last week's number without explanation
  destroys trust faster than being late.
- **Fast by default.** For a simple ask, this is a 3-second mental pass, not a ritual.

## Output shape

- **Verdict:** READY / FIX-FIRST + the blocking issue if any.
- **Checklist:** each item pass/caveat/fail.
- **Caveats to carry:** the MEDIUMs that ship alongside the answer.

## Worked example

> **Before sending "Q2 revenue = $4.2M":**
> - correctness ✓ · governed definition ✓ · quality ✓ · assumptions stated ✓
> - reconciliation ✗ — last month's deck said $4.5M. **FIX-FIRST:** reconcile before send
>   (likely the refund-inclusion difference).

## Related

- `query-validation` · `data-quality-audit` · `metric-reconciliation` (skills) — the checks.
- `peer-review-template` (skill) — a second pair of eyes beyond this self-gate.
