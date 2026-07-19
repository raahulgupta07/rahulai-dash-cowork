---
name: sales-pipeline
when: on_intent
description: Map the sales/CRM pipeline as a stage funnel — open value by stage, conversion between stages, coverage vs target and deal aging — so City Holdings' B2B trade-sales and distribution teams (Pahtama, Premium) see where deals sit, where they stall and whether the pipeline is big enough to hit target.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "show the pipeline", "how much is in each stage", "pipeline coverage / is
  our pipeline enough to hit target", "where are deals stuck / aging", "stage conversion / funnel", "what's
  slipping this month". Needs: per-opportunity stage, value (MMK), owner/territory, created & stage-change
  dates, close date, target/quota for the period. Produces: a stage funnel with value + count, stage
  conversion %, coverage ratio vs target, an aging/slippage flag list, and the choke-stage to act on.
---

# sales-pipeline

Every B2B trade-sale and key-account deal at City Holdings moves through stages (Lead → Qualified → Proposal → Negotiation → Won/Lost). Managers need to see the whole pipeline at once: how much value sits in each stage, how deals convert stage-to-stage, whether there is enough open pipeline to cover the target, and which deals have gone stale. This skill turns the raw opportunity table into that funnel picture so the team chases the right deals and the forecast has a real basis instead of gut feel.

## The method
1. **Snapshot the open pipeline.** Sum `value` (MMK) and count deals per stage for the stated period; separate open from already Won/Lost so the funnel isn't inflated by closed deals.
2. **Stage conversion.** Between adjacent stages, conversion = deals (or value) advancing ÷ deals that entered the stage. Read the funnel top-to-bottom to find the choke stage (biggest drop).
3. **Coverage ratio.** `coverage = open weighted-or-gross pipeline ÷ remaining target`. Rule of thumb ~3× gross (or ~1× weighted) to safely hit target; state which basis you used.
4. **Aging & slippage.** Deal age = today − last stage-change date; flag deals past the stage's normal dwell time and any whose close date has already slipped once or more. Aging value is the risk.
5. **Diagnose & act.** Name the choke stage, the aged/slipping value, and whether coverage is short — then the specific move (feed top-of-funnel, unstick Proposal, re-date or disqualify stale deals).

## Interpretation rules (guardrails)
- Real numbers only, in MMK; state the **period** and the as-of snapshot date (pipeline is a moving picture).
- **Exclude stale and duplicate deals** — deals with no activity for a long window or past close date bloat coverage; dedupe the same account/deal; never fabricate a deal or a value.
- Don't count Won/Lost in "open pipeline"; keep the funnel to open stages only.
- Coverage without weighting flatters early-stage pipeline — show both gross and stage-weighted where possible, and state the multiple.
- A big Stage-1 number is not health — conversion and aging decide whether it's real.
- Segment (distribution vs trade-sales vs retail) before comparing; the stages and cycle differ by channel.

## Output shape
- **Headline:** open pipeline value (MMK), coverage vs target (× and short/OK), and the choke stage.
- **Funnel table:** per stage — value (MMK) + deal count + stage conversion %; aging value flagged.
- **Chart:** stage funnel bar; aging buckets (hand to `visualization-builder`).
- **So-what:** the one stage to unblock + the stale value to clean, plus what it means for the forecast (→ `sales-forecast`), coverage gaps → `quota-attainment`, deck → `pdf-report`, tracker → `excel-workbook`.

## Worked example
> **User:** "Show the trade-sales pipeline for Q3 and tell me if we'll hit target."
>
> Open pipeline **MMK 1.42B** across 68 deals; remaining Q3 target MMK 620M → gross coverage **2.3×** (weighted **0.9×** — short). Funnel: Qualified MMK 610M → Proposal MMK 250M is the choke (only 41% of value advances). **MMK 310M** sits in deals aged >45 days with no movement, MMK 90M already slipped once.
>
> **So what:** coverage is thin on a weighted basis and the Proposal stage is leaking — run a proposal-review blitz on the top 10 Qualified deals and disqualify/re-date the MMK 310M stale block before it flatters the forecast. Feed the weighted number to `sales-forecast`.

## Related
- `sales-forecast` (skill) — turns this pipeline into a weighted number vs run-rate.
- `deal-velocity` (skill) — the cycle-time/velocity view of the same stages.
- `win-rate` (skill) — supplies the stage/segment conversion rates this funnel uses.
