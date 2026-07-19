---
name: span-of-control
when: on_intent
description: Span-of-control and org-layer analysis for City Holdings HR (~8,000 staff) — manager-to-report ratios, management layers from top to frontline, and structural outliers (overloaded managers, thin spans, empty layers). Shows where the org is over-layered or stretched, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about span of control, manager-to-report ratios, org layers/depth, management
  overhead, or org-structure efficiency. Data needed: an org/reporting table (employee id, manager id, unit,
  grade). Output: average span, layer count, manager:report distribution, and structural outliers — PII-safe,
  aggregate only.
---

# span-of-control

How City Holdings is shaped — how many people each manager leads and how many layers sit between the group MD and
a shop-floor cashier — drives both cost and speed. Too many layers slows decisions and adds management overhead;
spans that are too narrow mean expensive managers leading two or three people, while spans too wide leave teams
unsupported. Averaged across ~8,000 staff these problems disappear; per unit they're actionable. This skill reads
the reporting structure to show real spans, layers and the structural outliers worth a redesign conversation.

## The method

1. **Span of control.** For every manager, `span = direct_reports`. Report the **average and median** span group
   and per unit, plus the distribution (how many managers at 1–2, 3–5, 6–9, 10+). Median beats mean — a few huge
   spans distort the average.
2. **Layers / org depth.** Walk the `manager_id` chain from the top; `layers = longest chain to a frontline
   employee`. Report depth per business — a flat retail op and a deep corporate function differ legitimately.
3. **Management ratio.** `manager_ratio = managers / total_headcount` (and `IC:manager = individual_contributors /
   managers`) — the overhead lens. Rising ratio = more chiefs per worker.
4. **Structural outliers.** Flag: **overloaded** managers (span 10+, support risk), **thin** spans (1–2 reports =
   a possible redundant layer), **single-report chains** (manager→one manager→one manager = pure layering), and
   any reporting loops/orphans (data errors).
5. **Unit comparison.** Rank units by average span and by layer count (minimum size applied); name the over-layered
   or over-stretched units with their numbers.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Report spans and layers as structural aggregates; a thin span can identify a named
  manager and their report, so keep it at unit/distribution level and suppress cells below a threshold (< 5) where
  a person would be identifiable. Say so.
- **Real numbers only; state the as-of date.** Reporting lines change constantly — label the snapshot.
- **Context, not a universal target.** There is no single "correct" span — a warehouse team supports a wide span, a
  specialist function doesn't. Compare within like functions before flagging.
- **Thin span ≠ automatic cut.** A 2-report span may be a genuine specialist lead — present as a review flag, not a verdict.
- **Clean the graph first.** Loops, orphans (no manager) and self-manager rows are data errors — fix/flag before
  computing depth, or layers are wrong.
- **NULL manager/unit never wins.** Unmapped reporting lines are a data gap, excluded from the structure metrics.

## Output shape

- **KPIs:** group average/median span, max layers, manager ratio, # overloaded + # thin-span managers.
- **Tables:** span distribution (banded) · span & layers by unit (ranked) · outlier list (overloaded/thin/single-chain).
- **Charts:** span distribution histogram, layers-by-business bar. Hand off to `dashboard-pro` for the org-structure
  view, `excel-workbook` for the manager table.
- **So-what:** the over-layered unit and the overloaded managers, with the delayering/rebalancing action and counts.

## Worked example

> **City Holdings HR — org structure snapshot, group ~8,000.**
> Group average span **6.1**, median **5**; **8 layers** deep in corporate vs 4 in retail stores. Manager ratio
> **13%**. Distribution shows **34 managers with 1–2 reports** (mostly corporate) and a handful of **single-report
> chains** in one head-office function = pure layering that slows decisions. Meanwhile several **City Mart store
> managers carry 14+ direct reports** with no supervisor layer — over-stretched. **Decision:** delayer the
> single-report corporate chain (removes a layer, speeds approvals) and add a shift-supervisor tier under the
> stretched store managers to bring their span back toward the group median. (Cells small enough to identify a
> manager suppressed.)

## Related

- `headcount-planning` (skill) — the budgeted structure this measures the shape of.
- `payroll-analysis` (skill) — management overhead cost of thin spans and extra layers.
- `workforce-planning` (skill) — role-level supply/demand that a delayering changes.
