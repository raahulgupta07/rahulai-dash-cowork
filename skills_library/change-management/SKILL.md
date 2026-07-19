---
name: change-management
when: on_intent
description: IT change management analysis for City Holdings corporate IT — change success rate, failed and backed-out changes, emergency change rate, and change-caused incidents across stores POS, ERP, network, and cloud. Shows whether changes ship safely or cause the outages.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about change success/failure, failed or backed-out changes, emergency change rate,
  changes causing incidents, or change volume by type/team. Data needed: a change log (change id, type standard/
  normal/emergency, implemented datetime, status successful/failed/backed-out, linked incident flag, affected
  system/site, team, window). Output: change success rate, failed/emergency rates, and change-caused incidents.
---

# change-management

Most City Holdings outages don't come from nowhere — they come from a change. A release to the POS platform, an
ERP patch, a firewall rule pushed to production. Well-governed change ships improvements safely; poorly-governed
change is the leading cause of unplanned downtime. This skill reads the change log to show how many changes
succeed, how many fail or back out, how often teams bypass the process with emergency changes, and which changes
caused incidents — so change control tightens where it's actually leaking.

## The method

1. **Change success rate.** `success_% = successful_changes / total_changes × 100`. The headline health metric.
   Report by change type — standard (pre-approved) should be near-perfect; normal and emergency carry the risk.
2. **Failed + backed-out rate.** `failure_% = (failed + backed_out) / total × 100`. A backout is a change that
   went wrong in production — track it separately from a failed (never-landed) change; both matter, differently.
3. **Emergency change rate.** `emergency_% = emergency_changes / total × 100`. A high rate means the normal
   process is being bypassed — emergencies skip review and correlate with failure. This is a governance signal.
4. **Change-caused incidents.** Count incidents linked to a change (`linked_incident` / change-freeze breaches).
   `change_caused_% = change_linked_incidents / total_incidents`. The direct line from change to downtime.
5. **By team + system.** Success and failure per team and system; rank by failure contribution so a high-volume
   risky team/system outranks a tiny one. Name the pair driving most change-caused incidents.

## Interpretation rules (guardrails)

- **Real numbers only.** Don't infer a change outcome to close a record; a change with no recorded outcome is
  "unknown", excluded from the success denominator with the exclusion stated.
- **Failed vs backed-out, separated.** They mean different things — never-landed vs landed-and-reverted; blending
  them hides the production-impact ones.
- **State the period + volume.** A team at 100% success on 4 changes isn't your safest; apply a minimum volume
  (n ≥ 20) before ranking.
- **Emergency rate is context.** A spike in emergencies during an incident storm is expected — separate genuine
  emergencies from process-avoidance, and state the period.
- **Findings, not blame.** Attribute to teams, systems, and change types, never to individuals. A NULL team/system
  never ranks — flag the capture gap.

## Output shape

- **KPIs:** change success %, failed/backed-out %, emergency %, change-caused incident %.
- **Tables:** success/failure by change type · emergency rate by team · change-caused incidents by system.
- **So-what:** the team × change-type to add review to, and the failed changes/incidents it would prevent.
- Hand off to `dashboard-pro` for the success + emergency-rate view, `pdf-report` for a change-advisory review.

## Worked example

> **Corporate IT — change management, monthly.**
> 318 changes at **94% success**, but the store POS platform team runs a **19% emergency rate** (vs 4% group) and
> a **12% backout rate** — their emergency changes skip review and revert in production. Change-caused incidents:
> **34% of all P1/P2 incidents** traced to a change, concentrated in the POS Thursday-night window. **Decision:**
> require CAB review for POS changes (kill the emergency bypass) and add a staged-rollout + smoke test to the
> Thursday window — attacks the team and window driving most change-caused downtime, targeting the 12% backout
> rate directly.

## Related

- `incident-analysis` (skill) — the incidents these changes cause.
- `system-uptime` (skill) — the availability impact of failed changes.
- `patch-compliance` (skill) — patching delivered through the change process.
