---
name: contact-center
when: on_intent
description: Reports contact-center operational health — call/chat volume, average handle time, wait time, abandonment, and SLA/service-level attainment — for City Holdings customer service across phone, chat, and online support.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about call/contact volume, AHT (handle time), wait/queue
  time, abandonment rate, service level / SLA, occupancy, or staffing/peak-hour load.
  Needs a contacts table (queue timestamps, handle duration, abandoned flag, agent/queue);
  produces the operational KPI set with trend, peak profile, and the constraint to fix.
---

# contact-center

The contact center is where City Holdings customer service is felt in real time — a long queue or a dropped call is a lost sale and a bruised relationship. These operational KPIs decide both cost (staffing) and experience (wait, abandonment). This skill reports the standard set honestly, shows the intraday peak that drives staffing, and names the one constraint moving the numbers, so the business fixes the bottleneck instead of adding blanket headcount.

## The method

1. **Scope.** State the period, queue/channel, and hours of operation. Contacts = calls + chats offered.
2. **Volume** — contacts offered per interval (day, and per hour to find the peak). Split offered vs answered vs abandoned.
3. **AHT (Average Handle Time)** = (total talk + hold + after-call work) ÷ answered contacts. Report in seconds/minutes.
4. **Wait time** — average speed of answer (ASA) and the queue-time distribution; a mean hides the long tail, so also report a high percentile (e.g. p90).
5. **Abandonment** = abandoned ÷ offered × 100. Optionally exclude very-short abandons (<5s misdials) and say so.
6. **Service level / SLA** = % of contacts answered within the target threshold (e.g. 80% within 20s). Report against the agreed target. Occupancy = handle time ÷ paid time if staffing is in scope.
7. **Peak profile & constraint** — overlay volume, wait, and abandonment by hour to locate where service level breaks.

## Interpretation rules (guardrails)

- **Real numbers only.** Compute from the actual contact log; never invent an SLA %. State the period and offered count.
- **State the SLA target.** Service level is meaningless without its threshold — always report "X% within Ys" against the agreed target, not a bare percentage.
- **Means hide tails.** Pair every average (AHT, wait) with a percentile; the abandoned customers live in the tail.
- **Abandonment ties to wait, not to agents.** Read them together — high abandonment with low wait is a different problem (menu/routing) than high abandonment with high wait (understaffing).
- **Minimum sample / low-volume intervals.** Don't rank a queue's SLA off a handful of contacts; label thin intervals indicative.
- **PII care.** Report by queue/agent/interval; never expose caller identity.

## Output shape

- **KPI row:** volume, AHT, ASA (+p90 wait), abandonment %, service level vs target — for the period, with trend arrows.
- **Peak chart:** volume vs wait vs abandonment by hour-of-day.
- **So-what:** the interval/queue where SLA breaks and the lever (staffing, routing, AHT) that recovers it.
- Hand off to `first-contact-resolution` for repeat-driven volume, `dashboard-pro` / `excel-workbook` for the ops board.

## Worked example

> **City Holdings call center, last month, 96,400 calls offered.**
>
> **AHT 5m10s · ASA 42s (p90 3m18s) · abandonment 9.4% · SLA 71% within 20s (target 80%).**
> - Volume and abandonment both spike 11:00–13:00; SLA in that window falls to 52%.
> - **So what:** the miss is a lunchtime staffing gap, not a handle-time problem (AHT is flat all day) — shift 4 agents into the 11–13 window before adding headcount.

## Related

- `first-contact-resolution` (skill) — repeats that inflate this volume.
- `service-ticket` (skill) — the non-real-time backlog behind the queue.
- `csat-nps` (skill) — does wait time show up in the satisfaction score?
