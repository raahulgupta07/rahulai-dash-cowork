---
name: system-uptime
when: on_intent
description: System availability analysis for City Holdings corporate IT — uptime %, downtime minutes, planned vs unplanned, and business impact across stores POS, ERP, network, and cloud services. Shows which systems are reliable and what outages cost.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about availability, uptime %, downtime, outages, SLA availability targets, or the
  business impact of systems being down. Data needed: an availability/monitoring log (system/service, up/down
  intervals or outage events with start/end, planned flag, affected sites/users) and the availability target.
  Output: uptime % vs target, downtime minutes split planned/unplanned, and impact ranked by system.
---

# system-uptime

When a City Holdings system is down — the POS network across a region, the ERP during a stock count, a cloud
service at head office — trading stops and people wait. This skill reads the availability log to show which
systems hit their uptime target and which don't, how much of the downtime was avoidable, and what it cost the
business — so investment goes to the systems whose outages actually hurt.

## The method

1. **Availability %.** `availability_% = uptime / total_time × 100`, where `uptime = total_time − downtime` and
   `downtime = Σ outage_durations`. Compute per system and roll up to a group figure. State the window (a month
   of 43,200 minutes) so the "three nines" claim is reproducible.
2. **Vs target.** Compare each system to its availability target (e.g. 99.9%) and translate the gap into MINUTES,
   not just decimals — 99.5% vs 99.9% is ~2.9h/month of lost service, a tangible number.
3. **Planned vs unplanned.** Split downtime by the `planned` flag. Planned maintenance in a window is not a
   failure; unplanned downtime is the reliability signal — report unplanned as the headline.
4. **Business impact.** Weight downtime by scope (sites affected, users, trading hours) so a 5-minute POS outage
   across 40 stores outranks a 2-hour outage on an internal test box.
5. **Rank + attribute.** Name the systems furthest below target by UNPLANNED impact-weighted downtime; that list
   is the reliability backlog.

## Interpretation rules (guardrails)

- **Real numbers only.** Don't infer uptime for a gap in the monitoring feed; a monitoring blackout is "unknown",
  excluded with the exclusion stated — never assume a system was up because nothing logged.
- **Separate planned from unplanned.** Counting scheduled maintenance as downtime punishes good hygiene; report
  them apart and headline unplanned.
- **State period + scope.** Availability is meaningless without its window and what "total_time" covers (24×7 vs
  trading hours). Weight by sites/users for impact.
- **A nine is minutes.** Always translate % into downtime minutes and, where known, MMK of lost trading — that's
  what a decision-maker acts on.
- **Findings, not blame.** Attribute to systems and change events. A NULL system never ranks — flag the gap.

## Output shape

- **KPIs:** group availability %, unplanned downtime minutes, systems below target, worst single outage.
- **Tables:** availability % vs target by system · planned/unplanned split · impact-weighted downtime ranking.
- **So-what:** the system whose unplanned downtime to attack first, and the minutes (and MMK) it would recover.
- Hand off to `dashboard-pro` for the availability heatmap, `pdf-report` for a reliability review.

## Worked example

> **Corporate IT — availability, May.**
> Group availability **99.72%** against a 99.9% target = ~121 minutes/month short. By system: the store POS
> network sits at **99.4%** (unplanned), driving 78% of impact-weighted downtime because outages hit 40+ stores
> at once; ERP and cloud met target. Two unplanned WAN failures caused most of the POS downtime. **Decision:**
> fund a redundant WAN path on the worst region's POS network — closing that gap lifts group availability to
> ~99.88% and recovers an estimated 18 trading-hours/month.

## Related

- `incident-analysis` (skill) — the incidents behind the unplanned downtime.
- `capacity-planning` (skill) — capacity-driven outages before they happen.
- `change-management` (skill) — planned-maintenance windows and change-caused outages.
