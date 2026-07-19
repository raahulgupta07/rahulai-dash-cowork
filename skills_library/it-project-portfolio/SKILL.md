---
name: it-project-portfolio
when: on_intent
description: IT project portfolio analysis for City Holdings corporate IT — project health (RAG) status, schedule and budget variance, and delivery/at-risk mix across the IT change programme. Shows which initiatives are on track and which need intervention now.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about the IT project portfolio, project health/status (RAG), schedule or budget
  variance, at-risk/delayed projects, or delivery vs plan across programmes. Data needed: a project register
  (project id, name, status/RAG, planned vs actual start/end, planned vs actual/forecast cost, % complete, owner,
  programme, milestones). Output: portfolio health mix, schedule and budget variance, and at-risk projects ranked.
---

# it-project-portfolio

City Holdings' IT change — POS rollouts, ERP upgrades, network and cloud programmes — runs as a portfolio of
projects competing for the same budget and people. A green status that hides a slipping milestone, or a project
quietly eating its contingency, costs the business real money and delayed capability. This skill reads the project
register to show the true health mix, where schedule and budget are slipping, and which initiatives are genuinely
at risk — so leadership intervenes on the few that need it instead of trusting the RAG colour.

## The method

1. **Portfolio health mix.** Count projects by RAG status (Green/Amber/Red) and by stage. The headline shape —
   but RAG is self-reported, so validate it against the variance metrics below rather than trusting the colour.
2. **Schedule variance.** `schedule_variance = forecast_end − planned_end` (days) and `% complete vs % time
   elapsed`. A project 40% complete at 70% of its timeline is behind, whatever its RAG says.
3. **Budget variance.** `budget_variance_% = (forecast_cost − planned_cost) / planned_cost × 100` in MMK. Flag
   overruns and, equally, projects burning contingency early — the leading indicator of a future red.
4. **At-risk detection.** Combine amber/red RAG with real slippage (schedule and/or budget variance past a
   threshold) and stalled milestones. A green project with a 20% budget overrun is a mislabelled risk — surface it.
5. **Rank + attribute.** Order projects by combined schedule × budget × business-criticality exposure; name the
   at-risk few and the specific driver (scope, dependency, resource) for each.

## Interpretation rules (guardrails)

- **Real numbers only.** Don't infer a % complete or a forecast cost to fill a gap; a project with no reliable
  progress data is "unmeasured", reported separately — never guess it green.
- **Validate RAG against variance.** Self-reported status is the claim; schedule and budget variance are the
  evidence. When they disagree, report the disagreement — a green with a red variance is the finding.
- **State the period + basis.** Variance depends on the baseline (original vs re-baselined plan) — state which, so
  the number is defensible, and give costs in MMK.
- **Small variance ≠ noise on big budgets.** A 5% overrun on a large ERP programme is a bigger MMK exposure than a
  50% overrun on a tiny one — rank by MMK, not %.
- **Findings, not blame.** Attribute to projects, programmes, and drivers, never to named managers. A NULL
  project/status never ranks — flag the register gap.

## Output shape

- **KPIs:** projects Red/Amber/Green, portfolio budget variance (MMK), count at-risk, on-time delivery %.
- **Tables:** health mix by programme · schedule variance ranked · budget variance (MMK) · at-risk with driver.
- **So-what:** the projects to intervene on now, the driver of each, and the MMK/schedule exposure at stake.
- Hand off to `dashboard-pro` for the portfolio RAG + variance view, `pdf-report` for a steering-committee pack.

## Worked example

> **Corporate IT — project portfolio, quarterly review.**
> 26 projects: 18 Green, 5 Amber, 3 Red. But variance validation flags **2 "Green" projects as mislabelled** — the
> POS-refresh rollout is 45% complete at 72% of its timeline (schedule red) and the ERP-upgrade is +14% over
> budget (MMK 210M exposure) burning contingency early. Portfolio budget variance +6% (MMK 480M). **Decision:**
> escalate the two mislabelled greens to the steering committee with their real drivers (POS = vendor dependency
> slip; ERP = scope creep), and re-baseline before the overrun compounds — intervenes on the largest MMK exposures
> the RAG colour was hiding.

## Related

- `asset-inventory` (skill) — the refresh backlog these projects deliver.
- `capacity-planning` (skill) — the capacity programmes in the portfolio.
- `cloud-cost` (skill) — the optimization initiatives tracked here.
