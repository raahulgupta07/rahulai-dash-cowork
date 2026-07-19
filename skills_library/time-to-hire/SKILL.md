---
name: time-to-hire
when: on_intent
description: Time-to-hire and requisition-aging analysis for City Holdings HR (~8,000 staff) — days per hiring stage, open-req aging, and where vacancies stall. Shows which roles and stages slow hiring so the group fills stores and kitchens faster.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about time-to-hire, time-to-fill, how long roles stay open, requisition aging, or
  where hiring stalls. Data needed: requisitions/applicants with stage timestamps (open date, screen, interview,
  offer, accept, start) and a status. Output: median stage durations, aging buckets, and the bottleneck stage —
  PII-safe, aggregate only.
---

# time-to-hire

An open requisition at City Holdings is a cost: a City Mart till uncovered, a Seasons kitchen short a cook,
overtime paid to plug the gap. The group runs thousands of hires a year, and a single group-average "38 days"
hides the reqs that sit open for months. This skill reads requisition and applicant timestamps to show how long
each stage really takes, which open roles are aging, and the one stage that is the bottleneck — so recruiters
attack the slow step instead of chasing a flat average.

## The method

1. **Time-to-fill vs time-to-hire.** `time_to_fill = start_date − requisition_open_date`; `time_to_hire =
   start_date − application_date` (per hired candidate). Report BOTH — fill measures the business's wait, hire
   measures the candidate's journey. Use **median**, not mean (a few 200-day reqs skew the average).
2. **Stage durations.** Median days between consecutive stamps: open→screen, screen→interview, interview→offer,
   offer→accept, accept→start. These sum (roughly) to time-to-fill and expose which step eats the calendar.
3. **Open-req aging.** For still-open reqs, `age_days = today − open_date`; bucket < 30 / 30–60 / 60–90 / 90+ and
   count by company/function. 90+ day reqs are the escalation list.
4. **Bottleneck stage.** Rank stage medians; the longest relative to a healthy benchmark is the bottleneck. Split
   by role family — a warehouse picker and a finance manager have very different reasonable timelines.
5. **Offer-latency check.** offer→accept dragging = comp indecision or slow approvals; separate it from sourcing
   delay so the fix lands in the right place.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never expose an individual candidate's timeline or a role cut so thin it names a
  person. Suppress groups with fewer than 5 reqs/hires before reporting a median, and say so.
- **Median over mean; state the period + role scope.** One stale req shouldn't define the group; label window and roles.
- **Count only filled reqs in time-to-fill.** Open reqs have no fill date — they belong in aging, not the fill median.
- **Age is relative to the role.** A 60-day fill is fast for a store manager, slow for a cashier — benchmark within family.
- **Cancelled/on-hold reqs excluded.** A req frozen by a hiring freeze isn't a recruiter delay — flag and exclude.
- **NULL stage dates never win.** Missing stamps are a data gap, excluded from the stage median, never a "0-day" stage.

## Output shape

- **KPIs:** median time-to-fill, median time-to-hire, open reqs 90+ days, % reqs filled within target SLA.
- **Tables:** stage durations (median days) · open-req aging by company/function (bucketed).
- **Charts:** stage-duration bar, aging distribution. Hand off to `dashboard-pro` for the aging heatmap,
  `excel-workbook` for the req-level table.
- **So-what:** the bottleneck stage and the aging hotspot, each with the day count and req count.

## Worked example

> **City Holdings HR — open reqs as of month-end, group ~8,000.**
> Median time-to-fill **41 days** (retail 28, corporate 63). Stage medians: open→screen **12**, screen→interview 6,
> interview→offer 9, **offer→accept 9**, accept→start 5. The bottleneck for corporate roles is **open→screen at 12
> days** — reqs wait on hiring-manager triage. Aging: **7 reqs open 90+ days**, all City Care pharmacist roles (a
> licensing-supply constraint, not recruiter speed). **Decision:** add a 48-hour manager-triage SLA on corporate
> reqs (removes ~7 days) and escalate the pharmacist reqs to targeted licensed-hire sourcing. (Families < 5 reqs suppressed.)

## Related

- `recruitment-funnel` (skill) — the conversion at each stage this measures the duration of.
- `headcount-planning` (skill) — lead times feed how early a req must open to hit a start date.
- `dashboard-pro` (skill) — renders the requisition-aging heatmap.
