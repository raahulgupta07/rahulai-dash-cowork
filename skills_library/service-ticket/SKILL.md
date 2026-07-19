---
name: service-ticket
when: on_intent
description: Analyzes customer service ticket flow — aging, backlog, resolution time, reopen and SLA-breach rates — for City Holdings support across call center, stores, pharmacy, and online, so the queue gets cleared by priority not by panic.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about tickets, backlog, ticket aging, resolution/turnaround
  time, open vs closed, overdue/SLA-breached tickets, or reopen rate. Needs a ticket table
  (created/resolved timestamps, status, priority, category, assignee); produces the flow
  KPIs with an aging profile and the oldest/at-risk tickets to clear first.
---

# service-ticket

Behind the real-time queue sits the backlog — the tickets that outlive a single contact. If City Holdings lets them age, a solvable pharmacy or online-order issue becomes a churned customer and a public complaint. This skill measures how fast tickets flow, how old the open pile is, and which ones breach SLA, so the team clears the queue by risk and age rather than by whoever shouted last — protecting both the customer and the SLA.

## The method

1. **Scope.** State the period, channel, and priority scope. Separate the flow (created vs resolved in the window) from the standing backlog (open right now).
2. **Backlog & flow** — open at end of period, plus created and resolved in-period. Net change = created − resolved; a persistently positive net means the queue is growing.
3. **Resolution time** = resolved_at − created_at, per ticket. Report the median (robust) and a high percentile (p90) — averages hide the stuck tail. Optionally net out on-hold/waiting-on-customer time and say so.
4. **Aging profile** — bucket OPEN tickets by age (0–1d, 2–3d, 4–7d, 8–14d, 15+d). The old buckets are the risk.
5. **SLA breach** = tickets past their priority's resolution target ÷ total in scope × 100. Report against the agreed target per priority.
6. **Reopen rate** = reopened tickets ÷ resolved × 100 — a "closed" that bounces back is not resolved (ties to `first-contact-resolution`).
7. **Prioritize** — rank open tickets by (breached/at-risk) then age then priority; that's the clear-first list.

## Interpretation rules (guardrails)

- **Real numbers only.** Compute from the actual ticket timestamps; never estimate a backlog or resolution time. State the period and counts.
- **Median + percentile, never a lone mean.** One 60-day stuck ticket distorts the average; report median and p90.
- **Separate backlog from flow.** "500 tickets" open now is a different statement than "500 created this month" — never conflate a stock with a flow.
- **State the SLA target per priority.** Breach % is meaningless without the target; a P1 and a P4 have different clocks.
- **Exclude waiting-on-customer honestly.** If you net out hold time, say so — and don't let it hide a team that never follows up.
- **PII care.** Report by category/priority/assignee; never expose ticket contents with customer identity.

## Output shape

- **Flow KPI row:** open backlog, created, resolved, net change, median + p90 resolution time, SLA-breach %, reopen % — for the period.
- **Aging chart:** open tickets bucketed by age, breached highlighted.
- **Clear-first table:** the oldest / at-risk open tickets by category and assignee.
- Hand off to `complaint-analysis` for what the tickets are about, `contact-center` for the live queue, `dashboard-pro` / `excel-workbook` for the ops board.

## Worked example

> **City Mart online support, last month, 4,120 tickets.**
>
> **Backlog 610 open (net +140) · median resolution 1.8d, p90 9.4d · SLA breach 14% · reopen 7%.**
> - 96 tickets are 15+ days old, almost all "refund not received" pending finance sign-off.
> - **So what:** the backlog is growing on one dependency — a finance approval step, not agent capacity. Escalate the 96 aged refunds as a batch and add a 3-day finance SLA to that step.

## Related

- `first-contact-resolution` (skill) — reopens and repeat contacts feeding the backlog.
- `complaint-analysis` (skill) — the categories behind the tickets.
- `contact-center` (skill) — the real-time queue this backlog sits behind.
