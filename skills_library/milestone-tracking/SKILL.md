---
name: milestone-tracking
when: on_intent
description: Tracks milestone slippage and on-time delivery across City Holdings' projects — planned vs actual/forecast dates, days of slip, and on-time %. The PMO's early-warning lens; a red SPI usually shows up first as a slipped milestone.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "which milestones are late / how much have we slipped / on-time
  delivery rate / are we going to hit the go-live / milestone status". Needs milestones with
  planned dates, actual or forecast dates, and a status. Produces a slippage table + on-time %
  with the critical late milestones surfaced.
---

# milestone-tracking

SPI and CPI tell you a project is drifting; milestones tell you exactly which commitment will be
missed and by how many days. This skill is the PMO's leading indicator — it catches the slipped
design sign-off six weeks before it shows up as a cost overrun, and it holds delivery honest with a
hard on-time delivery rate rather than a subjective "mostly on track".

## The method

1. **Assemble milestones** — per milestone: project, name, planned date, actual date (if done) or forecast date (if open), status (done / in-progress / not-started / at-risk).
2. **Slippage** — slip days = actual/forecast date − planned date. Positive = late. Compute per milestone.
3. **On-time %** — of completed milestones in the period, share with slip ≤ 0 (or within an agreed grace, e.g. ≤ 2 days). This is the headline delivery-reliability number.
4. **Forward risk** — for open milestones, flag any whose forecast date already exceeds planned, and any critical-path milestone within its slip tolerance.
5. **Aging** — how long at-risk milestones have been slipping (a milestone re-forecast three times is a governance red).
6. **Rank** — largest slips and nearest critical milestones first, not alphabetical.

## Interpretation rules (guardrails)

- **Real dates only.** Don't invent a forecast — a milestone with no forecast date is UNKNOWN, and unknown near a go-live is itself a red.
- **State the period and as-of date.** On-time % over "this quarter's completed milestones" ≠ life-to-date; name the window.
- **Completed vs open are different questions.** On-time % is a backward-looking reliability score; forward risk is the open pipeline — never blend them into one %.
- **A re-baselined date is not on-time.** If the plan was moved to absorb a slip, measure against the ORIGINAL baseline or flag the re-baseline explicitly.
- **Note estimates.** Forecast dates are softer than actuals; label the forward-risk section as forecast.

## Output shape

- **Milestone line:** on-time % (completed) · #late open · biggest slip (days) · nearest critical milestone + its risk.
- **Slippage table:** project · milestone · planned · actual/forecast · slip days · status.
- **So-what:** the 1-2 milestones to escalate now. Hand off to `dashboard-pro` for the milestone timeline, `pdf-report` for the delivery review.

## Worked example

> **City Holdings — "Mandalay Mall Handover" programme, Q3 2026:**
>
> - On-time delivery (completed milestones this quarter): 11 of 15 → **73%**.
> - "Tenant fit-out sign-off" forecast **+18 days late**, re-forecast twice → aging governance red.
> - Critical: "Fire-safety certification" forecast 5 Sep vs planned 1 Sep → **+4 days**, and it gates the go-live.
> - **So what:** the 4-day cert slip pushes the public opening — escalate the certification vendor this week; the fit-out sign-off's repeated re-forecasts mean the reported date is no longer trustworthy.

## Related

- `project-health` (skill) — the SPI/CPI these slips drive.
- `resource-utilization` (skill) — the overbooked resource often gating the late milestone.
- `project-budget` (skill) — slipped milestones usually carry cost.
