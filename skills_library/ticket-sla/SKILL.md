---
name: ticket-sla
when: on_intent
description: IT support ticket SLA analysis for City Holdings corporate IT — response/resolution SLA attainment, breach counts and causes, and ticket aging across the service desk queues. Shows where the support promise is kept or broken.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about SLA attainment, SLA breaches, response/resolution time vs target, ticket
  aging, or overdue/backlog tickets by queue or priority. Data needed: a ticket log (ticket id, created/first-
  response/resolved datetime, priority, SLA target, queue/team, status, breach reason). Output: SLA % (response
  and resolution), breach counts and causes, and an aging profile ranked by queue with the worst named.
---

# ticket-sla

Every support ticket at City Holdings carries a promise — respond within X, resolve within Y. A breached SLA is a
store manager waiting on a fix, a finance user blocked at month-end, and an eroded trust in IT. This skill reads
the ticket log against its SLA targets to show exactly where the service desk is meeting or missing the promise,
why, and in which queue — so the team fixes the two queues causing most breaches instead of chasing the average.

## The method

1. **SLA attainment.** `SLA_% = tickets_met / total_tickets × 100`, computed SEPARATELY for response SLA
   (`first_response ≤ response_target`) and resolution SLA (`resolved ≤ resolution_target`). Report both — a fast
   ack with a slow fix is a real failure mode.
2. **Breach rate + severity.** `breach_% = 100 − SLA_%`; bucket lateness (≤1h / same-day / next-day / 2+ days
   over target). A 10-minute breach and a 3-day breach are not the same miss — weight by hours over target.
3. **Breach causes.** Group breaches by `breach_reason` (awaiting-user, vendor/3rd-party, capacity, misrouted,
   reopened, out-of-hours). This is the actionable Pareto of why.
4. **Aging profile.** For OPEN tickets, bucket by age (0-1d / 1-3d / 3-7d / 7d+) per queue and priority — the
   backlog that will breach next if untouched.
5. **By queue + priority.** SLA % per queue and priority; rank ascending by breach contribution
   (`queue_breaches / total_breaches`) so a big low-performing queue outranks a tiny perfect one.

## Interpretation rules (guardrails)

- **Real numbers only.** Never impute a resolution time to complete a record; a still-open ticket sits in the
  aging profile, not the resolution-SLA denominator — state the exclusion.
- **Define the clock precisely.** SLA depends entirely on target logic (business hours vs 24×7, pause-on-user-
  wait) — state the rule so 94% is reproducible.
- **State the period + volume.** A queue at 100% on 5 tickets isn't your best team; apply a minimum volume
  (n ≥ 30) before ranking, label thin queues.
- **Response and resolution stay separate.** Blending the two SLAs hides which half is failing.
- **A NULL queue/reason never wins.** Unattributed breaches are a data gap — exclude from "top cause", flag for
  capture. Findings attribute to queues and reasons, not named agents.

## Output shape

- **KPIs:** response SLA %, resolution SLA %, breach count, open backlog, aged (7d+) count.
- **Tables:** SLA % by queue · breach causes (Pareto) · aging buckets by priority.
- **So-what:** the queue × cause pair to fix first, and the breaches it would prevent.
- Hand off to `dashboard-pro` for the SLA + aging heatmap, `excel-workbook` for the breach line-list.

## Worked example

> **Service desk — SLA, week 26.**
> Response SLA **96.1%** but resolution SLA only **83.4%** across 1,740 tickets → 289 resolution breaches. Queue
> view: the ERP-Apps queue carries 44% of all breaches; the dominant cause is **awaiting 3rd-party vendor (37%)**,
> not internal capacity. Aging: 61 tickets are 7d+, all in the same queue. **Decision:** add a vendor-escalation
> SLA and a daily aged-ticket sweep on the ERP-Apps queue — closing half the vendor-wait breaches lifts group
> resolution SLA from 83.4% to ~88% and clears the aged backlog.

## Related

- `service-desk` (skill) — the volume, FCR and CSAT behind these tickets.
- `incident-analysis` (skill) — the P1/P2 incidents that spawn priority tickets.
- `dashboard-pro` (skill) — renders the SLA + aging view.
