---
name: new-product-pipeline
when: on_intent
description: Track the City Holdings NPD (new product development) stage-gate funnel — how many Seasons/own-brand ideas sit at each gate, gate-to-gate conversion, cycle time, and launch success rate. Pick it for "NPD pipeline", "stage-gate", "how many products in development", "launch success rate", "innovation funnel".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks about the new-product development pipeline, stage-gate funnel,
  how ideas progress to launch, or launch success. Needs pipeline items with a stage/gate and
  dates (project, current stage, entered-stage date; optional launch date, launch target).
  Produces a stage-gate funnel with conversion, cycle time and launch-success metrics.
---

# new-product-pipeline

Own-brand and Seasons growth depends on a healthy pipeline of ideas moving through development — not a graveyard of stalled projects. The NPD stage-gate funnel shows how many concepts sit at each gate (Idea → Screen → Develop → Test → Launch), what share survive each gate, how long they dwell, and how many launches actually hit plan. It tells City Holdings' R&D leadership whether the top of the funnel is full enough and the gates are doing their job.

## The method
1. **Define the gates and the current-stage snapshot.** Standard NPD stages: Idea · Screen · Develop · Test/Validate · Launch. Count live projects at each stage as-of a stated date — that's the funnel shape.
2. **Gate-to-gate conversion.** `conversion % = entered_next_gate ÷ entered_this_gate × 100` over a cohort of projects; the whole-funnel **idea-to-launch % = launched ÷ ideas_entered**.
3. **Cycle time.** Median days in each stage and total idea-to-launch lead time = `launch_date − idea_date`; flag stages where projects dwell far beyond the median (bottleneck gates).
4. **Launch success rate.** Of launched products, `success % = launches_meeting_target ÷ total_launches` where the target is a stated bar (e.g. first-90-day revenue ≥ plan, or still listed after 12 months). State the bar.
5. **Throughput & coverage.** Launches per period vs the innovation goal, and whether top-of-funnel idea inflow covers expected attrition to keep launch throughput on plan.

## Interpretation rules (guardrails)
- **Real pipeline rows only, in MMK where money appears.** Never invent projects, stages or launch numbers; a blank stage date = "unknown", not stage 0.
- **State the as-of date and the cohort.** A funnel snapshot (today's counts) and a cohort conversion (projects that entered last year) answer different questions — don't mix them.
- **Define launch success explicitly.** No success bar stated → report launch counts and cycle time only; never declare a launch "successful" without the criterion.
- **Survivorship cuts both ways.** Killed projects are a healthy gate working, not pure loss — report kills separately, don't hide them in the denominator.
- **Cycle time needs enough completed projects.** With few launches, report the range, not a confident median.

## Output shape
- **Funnel:** count at each gate (as-of date) + gate-to-gate conversion % + idea-to-launch %.
- **Cycle time:** median days per stage + total lead time + flagged bottleneck gate.
- **Launch success:** launches in period, success % vs the stated bar, kills.
- **So-what:** where to unblock or feed the funnel. Hand off to `dashboard-pro` for the live funnel, or `excel-workbook` / `pdf-report` for the gate review.

## Worked example
> **Seasons NPD pipeline, as-of Q2, success bar = first-90-day revenue ≥ MMK 50,000,000.**
> Funnel: Idea 60 · Screen 24 · Develop 11 · Test 6 · Launched (LTM) 5. Gate conversions 40% / 46% / 55% / 83%; **idea-to-launch 8.3%**. Median lead time 41 weeks, with Develop the bottleneck (median 18 weeks). Of 5 launches, **3 cleared the bar → 60% launch success**; *Seasons Chili Cashew* missed at MMK 31M.
> **Decision:** the funnel is top-light for a target of 8 launches/yr — feed more screened ideas and attack the Develop bottleneck; relaunch or kill the chili-cashew per `product-lifecycle`.

## Related
- `funnel-analysis` — the general stage-conversion engine this specialises for NPD gates.
- `innovation-metrics` — how much revenue the launches out of this pipeline actually generate.
- `roadmap-prioritization` — score which pipeline ideas deserve the next gate's resource.
