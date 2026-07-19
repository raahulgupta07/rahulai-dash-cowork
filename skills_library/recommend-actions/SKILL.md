---
name: recommend-actions
description: Answer "what should I do", "how do I fix/improve this", "what's the recommendation", "where should I focus". Turn drivers + forecast into a SHORT list of ranked actions, each with expected impact, a confidence level, and the trade-off. This is the prescriptive rung — the biggest gap in most analytics tools. Grounds every recommendation in the diagnostic + predictive evidence; never invents advice.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on prescriptive intent: "what should I do / recommend / how do I fix / improve /
  reduce / increase / where to focus / next steps / action". ALWAYS run diagnostic-why (and
  forecasting when relevant) FIRST — recommendations without drivers are guesses. Do NOT
  fabricate levers the data can't support.
---

# recommend-actions

The rung almost no BI tool reaches. Descriptive says "success is 63.3%." Diagnostic says
"Digital drove the change." Prescriptive says **"shift 15% of Ethical spend to Digital →
+4 pts, medium confidence, trade-off: Ethical reach −6%."** A ranked move, not a dashboard.

## The method

1. **Require evidence first.** Do NOT recommend from a bare number. Run (or reuse this
   turn's) `diagnostic-why` for the drivers, and `forecasting` if the ask is about hitting
   a target. If there's no diagnostic basis, say so and run it — don't guess.

2. **Derive candidate levers from the drivers.** Each top driver suggests a lever:
   - a member that's *winning* → do more of it (reallocate toward it).
   - a member that's *dragging* → fix the mechanism (out-of-stock, price, staffing).
   - a rate gap → close the numerator or denominator side that moved.
   Only levers the data supports — no generic "improve marketing".

3. **Estimate impact, confidence, and trade-off for each.**
   - **Impact** = a quantified expected change, grounded (e.g. "+4 pts" from the observed
     conversion gap × the reallocated volume). Show the arithmetic basis in one clause.
   - **Confidence** = LOW / MEDIUM / HIGH based on sample size, how clean the driver signal
     is, and whether it's a repeatable pattern vs a one-off.
   - **Trade-off** = what you give up (cost, reach, risk). Every real action has one.

4. **Rank and cut.** Order by impact × confidence, adjusted for effort. Return **2–3
   actions max** — a ranked shortlist beats a wish-list. Name the ONE to do first.

## Interpretation rules (guardrails)

- **No unquantified advice.** If you can't state an expected impact from the data, it's not
  a recommendation — it's a hypothesis; label it as a "test", not an "action".
- **State confidence honestly.** Prefer "medium confidence, +4 pts" over a confident-sounding
  round number. Never imply certainty the data doesn't have.
- **Always name the trade-off.** An action with no downside is usually an overclaim.
- **Respect governance/feasibility.** Don't recommend something the user can't act on or
  that violates a known constraint (budget cap, capacity).
- **Separate "do now" from "watch".** One clear first move; the rest ranked below.

## Output shape

- **Headline:** the top move in plain words.
- **Ranked actions (2–3):** action · expected impact · confidence · trade-off.
- **Do-first:** the single highest impact×confidence move.
- **Watch:** the risk to monitor (hand off to `metric-monitor`).

## Worked example

> **User:** "What should I do about the success rate?"
> *(diagnostic-why already found Digital = 85% of the lift; forecasting shows +11%/qtr)*
>
> **Answer:**
> **Two ranked moves — reallocate spend, then fix stockouts.**
> 1. **Shift 15% of Ethical spend → Digital.** Digital converts 3.1× Ethical and has
>    capacity. **Impact: +4 pts success · confidence: medium · trade-off: Ethical reach −6%.**
> 2. **Fix out-of-stock on the top-2 switched brands.** Out-of-stock drives 28% of brand
>    switching. **Impact: retain ~380 users · confidence: high.**
>
> **Do first:** the spend shift (fast, highest impact). **Watch:** Digital concentration —
> the whole metric now leans on one channel.

## Related

- `diagnostic-why` (skill) — MUST run first; supplies the drivers you recommend against.
- `forecasting` (skill) — grounds "will this hit target" recommendations.
- `what-if-scenario` (skill) — quantify a recommended lever before committing.
- `sense_maker` — the Watch/Act/Hold decision this skill turns into concrete actions.
- `metric-monitor` (skill) — set a watch on the risk you flagged.
