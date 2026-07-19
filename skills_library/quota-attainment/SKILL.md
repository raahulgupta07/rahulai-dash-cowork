---
name: quota-attainment
when: on_intent
description: Measure sales/CRM quota attainment — actual ÷ quota — per rep, territory and team, with pacing to period-end and distribution of the team against quota, so City Holdings' distribution and trade-sales managers (Pahtama, Premium) see who's on track, who's behind and whether the target is realistic.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "how are reps tracking to quota", "quota attainment / % to target", "who's
  ahead / behind", "will the team make the number", "attainment by territory / team", "is the quota fair".
  Needs: per-rep(/territory) actual bookings or sales (MMK), assigned quota for the period, period elapsed,
  and ideally prior-period attainment. Produces: attainment % per rep, pacing to period-end, the ahead/behind
  list, team attainment distribution, and the coaching/quota-reset action.
---

# quota-attainment

Quotas are how City Holdings turns the sales target into individual accountability. But a raw "62% to quota" mid-quarter says nothing until you know how much of the period is gone. This skill computes attainment properly, paces it to period-end, and shows the whole team's distribution against quota — so managers separate the rep who is genuinely behind from the one who's simply early in a long cycle, and see whether the quotas themselves are set fairly.

## The method
1. **Attainment.** `attainment = actual ÷ quota` per rep/territory/team for the period (MMK). Use booked/recognized consistently and state which.
2. **Pace it.** `required run-rate = remaining quota ÷ remaining days`; `projected attainment = actual ÷ elapsed-fraction ÷ quota` (linear) — flag reps whose pace won't reach 100%. Note lumpy cycles where linear pacing misleads.
3. **Distribution.** Show the spread — % of reps ≥100%, the median attainment, top and bottom. A team at 95% average but with 3 reps carrying it is a fragile number.
4. **Fairness check.** Compare quota vs territory potential/coverage (from `territory-analysis`); a rep chronically at 40% may have an oversized or thin territory, not a performance gap.
5. **Diagnose & act.** Per behind-rep, name whether it's pace, pipeline (→ `sales-pipeline`), or an unfair quota, and the specific action (coaching, pipeline feed, quota re-set).

## Interpretation rules (guardrails)
- Real numbers only, MMK; state the **period**, elapsed fraction, and booked-vs-recognized basis; don't fabricate a quota or an actual.
- **Exclude stale/duplicate deals** from actuals and don't double-count split-credit deals across reps — state the credit rule.
- Attainment without pacing is meaningless mid-period — always show elapsed % and projected end-of-period.
- Small territories/new reps distort — footnote ramp-up reps rather than ranking them against tenured peers.
- Average attainment hides concentration — show the distribution, not just the mean.
- A quota nobody hits isn't performance, it's a planning error — flag when the whole team is far below.

## Output shape
- **Headline:** team attainment % + pacing verdict (on track / short) + count of reps behind.
- **Table:** per rep — actual (MMK), quota (MMK), attainment %, projected EOP %, ahead/behind; Δ vs last period.
- **Chart:** attainment bar per rep vs 100% line; distribution histogram (hand to `visualization-builder`).
- **So-what:** the specific behind-reps and the lever each needs; pipeline gaps → `sales-pipeline`, territory fairness → `territory-analysis`, forecast impact → `sales-forecast`, tracker → `excel-workbook`.

## Worked example
> **User:** "How is the Upper Myanmar distribution team tracking to quota with 60% of the quarter gone?"
>
> Team **58% of quota** at 60% elapsed → projected **97%**, a shade short. 4 of 9 reps ≥100% pace; two reps carry the team. Rep Zaw at **31%** — but his territory potential is 1.8× the team median (oversized), not a coaching case; Rep Nu at **44%** has thin Proposal-stage pipeline.
>
> **So what:** the team is marginally short and fragile on two carriers — feed Nu's pipeline (real gap) and re-cut Zaw's oversized territory next cycle rather than coaching him for a quota he can't cover alone. Send the split to `territory-analysis`.

## Related
- `sales-pipeline` (skill) — shows whether a behind-rep has the coverage to catch up.
- `territory-analysis` (skill) — tests whether the quota matches territory potential.
- `sales-productivity` (skill) — the per-rep efficiency view behind attainment.
