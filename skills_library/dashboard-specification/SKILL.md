---
name: dashboard-specification
description: Turn a business need into a full dashboard requirement — the audience, the decisions it must support, the KPIs, the breakdowns, the layout order, and the filters — BEFORE any dashboard is built. The planning step that stops "a wall of every chart" and makes dashboard-pro build the right thing.
version: 1
scope: org
category: Documents
when_to_use: >
  Trigger BEFORE building a dashboard: "build a dashboard / I need a dashboard for X /
  monitor Y". Produces the spec that dashboard-pro then renders. Distinct from dashboard-pro
  (which is the DESIGN system); this decides WHAT goes on it and in what order.
---

# dashboard-specification

Most bad dashboards fail at the spec, not the styling — they show every chart instead of
answering a question. This skill defines what the dashboard is FOR first, so `dashboard-pro`
builds a focused tool, not a chart graveyard.

## The method

1. **Audience + decisions.** Who uses it, and what decisions must it support? Every element
   earns its place by serving a decision.
2. **Headline KPIs.** The 3-5 numbers that answer "are we OK?" — each with a comparison
   (vs target / vs last period) so a bare number becomes a signal.
3. **Breakdowns.** For each KPI, the ONE or two dimensions that explain it (the "why"
   drill), not every possible cut.
4. **Layout order.** Summary first (KPI rail), then the drivers, then detail — top-to-bottom
   in decreasing importance. Scanned, not read.
5. **Filters + grain.** The few controls that matter (date, segment) and the refresh cadence.

## Interpretation rules (guardrails)

- **Every tile serves a decision.** If no one acts on it, cut it.
- **KPIs carry a comparison.** A number without a benchmark isn't a KPI.
- **Summary before detail.** Leaders see status at a glance; detail is below the fold.
- **Limit the cuts.** 3-5 KPIs, 1-2 drivers each — a focused board beats a comprehensive one.
- **Hand build to dashboard-pro.** This is the spec; the design system renders it (your
  ONE artifact dashboard flow).

## Output shape

- **Purpose:** audience + the decisions it supports.
- **KPI rail:** the 3-5 headline metrics + their comparisons.
- **Drivers:** the breakdowns under each KPI.
- **Layout:** the top-to-bottom order + filters.

## Worked example

> **Need:** "a dashboard for our call center."
>
> **Purpose:** floor lead, daily — is performance on track, and where to intervene.
> **KPI rail:** success rate (vs 65% target) · total calls (vs yesterday) · avg handle time.
> **Drivers:** success by channel; calls by hour; handle time by agent.
> **Layout:** KPI rail → channel + hourly → agent table. Filter: date, region.
> Hand to dashboard-pro → renders as the artifact dashboard.

## Related

- `dashboard-pro` (skill) — the design system that builds this spec.
- `visualization-builder` (skill) — picks each tile's chart type.
- `metric-monitor` (skill) — turn a KPI into a proactive watch.
