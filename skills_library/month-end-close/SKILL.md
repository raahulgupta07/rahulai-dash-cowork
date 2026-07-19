---
name: month-end-close
when: on_intent
description: Orchestrate and track the controllership month-end accounting close across City Holdings companies — task status, blockers, close-day tracking, and readiness to publish. The "where are we in the close and what's holding it up" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about month-end / period-end close status, close calendar,
  what tasks are outstanding, who is blocking, which entities aren't ready, or "are we ready
  to close". Needs the close task list (owner, entity, due day, status) + the target close
  calendar; produces a close-day dashboard with a critical-path blocker list.
---

# month-end-close

The month-end close is a controlled, deadline-driven sequence: sub-ledgers cut off, accruals
post, recons clear, intercompany matches, then the trial balance locks and statements publish.
For a multi-company group like City Holdings, one late entity or one unreconciled control
account delays the whole consolidated close. This skill tracks the close as a critical path —
what is done, what is late, and what single blocker is on the longest chain — so the controller
acts on the constraint, not a wall of green ticks. Accuracy matters because a task marked "done"
that isn't means the group publishes on a false close.

## The method

1. **Anchor the calendar.** Establish period (e.g. Jun-2025), close-day 0 = last calendar day,
   and target publish day (e.g. WD+5 = 5th working day). Compute `close_day = working_days_since(day0)`.
2. **Roll up task status** per entity/task: `status ∈ {not_started, in_progress, blocked, done}`.
   `pct_complete = done / total_tasks`. Never count a `blocked` task as progress.
3. **Find the critical path.** Order tasks by dependency (cutoff → accruals → recon → intercompany
   → TB lock → consolidation → statements). The blocker on the latest-finishing chain sets the
   publish date; surface it explicitly, not just a count.
4. **Age the blockers.** For each `blocked`/overdue task: `days_late = close_day − due_day`. Flag
   any task past its due working day RED; due today AMBER.
5. **Gate readiness.** An entity is "ready to close" only when every task done AND every control
   recon cleared AND intercompany matched. The group is ready only when all entities are ready.

## Interpretation rules (guardrails)

- Real status only — read task states from the close tracker; never assume a task is done because
  its due day passed. State the period and reporting currency (MMK; note entity local currency if
  different, e.g. THB/USD subsidiaries).
- Ties must hold: `not_started + in_progress + blocked + done = total_tasks`. If they don't, flag
  the tracker as incomplete rather than reporting a percentage.
- A single blocked control account (e.g. bank recon not cleared) blocks the entity — do not report
  the entity as "95% ready" when the missing 5% is on the critical path.
- Flag data gaps ("Entity CV Retail has no cutoff task logged") — never fabricate a status or a
  close date.

## Output shape

- **Close-day header:** period · working day (WD+n) vs target · group % complete · GO / AT-RISK / LATE.
- **Blocker table:** task · entity · owner · due WD · days late · what it blocks downstream.
- **Entity readiness grid:** per company — tasks done/total, recons cleared, intercompany matched, ready?
- Hand off to `dashboard-pro` for the close-day tracker, `excel-workbook` for the task register,
  `pdf-report` for the close status memo to the group controller.

## Worked example

> **User:** "Where are we on the June close?"
>
> **AT-RISK — WD+4 of target WD+5; group 88% (44/50 tasks).**
> - Critical-path blocker: **CH Trading — bank reconciliation not cleared** (due WD+3, 1 day late) →
>   blocks TB lock → blocks consolidation. Everything else waits on this.
> - 4 of 5 entities ready; CH Trading holds 5 open tasks (1 blocked, 4 dependent).
> - **Action:** escalate the CH Trading bank rec today; if cleared by WD+5 AM, group still publishes
>   on target. All amounts MMK; THB subsidiary already translated.

## Related

- `close-checklist` (skill) — the reusable task/control list this tracks against.
- `account-reconciliation` (skill) — clears the control accounts that gate each entity.
- `intercompany-reconciliation` (skill) — the cross-entity match that gates consolidation.
