---
name: incident-analysis
when: on_intent
description: IT incident analysis for City Holdings corporate IT — incident volume, MTTR, MTBF, severity mix, and root-cause Pareto across stores POS, ERP, network, and cloud. Shows where outages hurt most and what keeps breaking.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about incidents, outages, MTTR/MTBF, incident volume, severity, repeat
  failures, or root cause. Data needed: an incident log (incident id, opened/resolved datetime, severity/priority,
  affected system/service/site, category, root_cause, downtime minutes). Output: MTTR/MTBF, volume by severity and
  system, and a root-cause Pareto with the top repeat offenders named.
---

# incident-analysis

Every IT incident at City Holdings — a POS lane down at a store, an ERP batch that fails overnight, a WAN link
that flaps — is lost trading time and support cost. This skill reads the incident log to show how often things
break, how long they stay broken, and WHY, so the infrastructure team fixes the two systems causing most of the
pain instead of firefighting the average.

## The method

1. **Volume + severity mix.** Count incidents per period, split by severity (P1/P2/P3/P4). A P1 store-wide POS
   outage and a P4 password reset are not the same event — weight and report them separately.
2. **MTTR (mean time to resolve).** `MTTR = Σ resolution_time / incident_count`, where `resolution_time =
   resolved_at − opened_at`. Report per severity and per system; a healthy P4 MTTR can hide a terrible P1 MTTR.
3. **MTBF (mean time between failures).** `MTBF = total_uptime_period / number_of_failures` per system — how
   often a given service breaks. Low MTBF = chronic instability, the retire/replace signal.
4. **Root-cause Pareto.** Group resolved incidents by `root_cause` (change, hardware, capacity, network, human,
   vendor). This is the actionable part — the ~20% of causes driving ~80% of incidents.
5. **Rank + attribute.** Name the systems with the worst MTTR AND highest volume, paired with their dominant root
   cause; that system × cause pair is the fix list.

## Interpretation rules (guardrails)

- **Real numbers only.** Never impute a resolved time to close a record; an open or unresolved incident is
  excluded from MTTR with the exclusion stated — don't fabricate a resolution.
- **State the period + volume.** MTTR on 3 incidents isn't a trend; apply a minimum volume (n ≥ 20) before ranking
  a system, and always give the reporting window in MMK-relevant business terms (e.g. trading hours lost).
- **Severity before averages.** Blend P1 and P4 and you flatter the number — always split MTTR by severity.
- **Findings, not blame.** Attribute to systems, causes, and change windows, never to named individuals.
- **A NULL system/cause never wins.** Unattributed incidents are a data-capture gap — exclude from "top cause",
  flag for backfill.

## Output shape

- **KPIs:** incident count, MTTR (by severity), MTBF (worst systems), P1 count, downtime minutes.
- **Tables:** volume by system × severity · MTTR by system · root-cause Pareto.
- **So-what:** the system × root-cause pair to fix first, and the incidents/downtime it would remove.
- Hand off to `dashboard-pro` for the trend + Pareto view, `pdf-report` for a monthly ops review.

## Worked example

> **Corporate IT — incident review, June.**
> 412 incidents, MTTR **4.6h** overall but **9.1h for P1**. By system: the store POS platform carries 38% of P1
> volume with the worst MTTR; ERP is stable (high MTBF). Root-cause Pareto: **change-related (41%)** dominates,
> concentrated in the Thursday-night release window. **Decision:** add a POS-specific change freeze on peak
> trading days and a pre-release smoke test — attacks the change cause on the worst system, which alone would cut
> P1 incidents ~30% and recover an estimated 26 trading-hours/month across stores.

## Related

- `system-uptime` (skill) — the availability impact of these incidents.
- `change-management` (skill) — the change window driving change-caused incidents.
- `service-desk` (skill) — the ticket volume these incidents generate.
