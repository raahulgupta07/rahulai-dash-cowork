---
name: resource-utilization
when: on_intent
description: Measures how heavily City Holdings' project resources (people/teams/roles) are loaded against capacity, plus billable vs non-billable split. The PMO capacity lens — finds the overbooked engineers and the idle benches before they become delivery risk or margin leak.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "who is over/under-allocated / are we at capacity / utilization
  rate / billable percentage / bench / resourcing for the next quarter". Needs allocated hours (or
  FTE) per resource/role, available capacity, and a billable flag. Produces a utilization vs
  capacity view with over-allocation and bench findings.
---

# resource-utilization

Projects slip because the same three specialists are booked at 130% while a whole role sits on the
bench — the schedule was never physically deliverable. This skill turns allocation data into an
honest capacity picture: who is overloaded, who is idle, and how much of the loaded time is actually
billable, so the PMO can re-plan before dates are missed.

## The method

1. **Define capacity** — per resource/role: available hours in the period (e.g. 22 working days × 8h = 176h, or FTE × standard hours). State the calendar assumption.
2. **Sum allocation** — allocated/planned hours across all projects per resource for the same period.
3. **Utilization** — utilization = allocated / capacity. > 100% = over-allocated (physically impossible plan); a healthy target band is typically 80–90% for delivery roles.
4. **Billable split** — billable % = billable hours / total allocated hours; separates chargeable delivery from internal/admin load.
5. **Bench** — capacity − allocated, per role; positive = idle capacity (MMK cost carried with no revenue/output).
6. **Rank** — most over-allocated resources (delivery risk) and largest idle benches (margin/cost leak).

## Interpretation rules (guardrails)

- **Real numbers only.** MMK for the cost of bench; don't invent an allocation — a resource with no plan rows is UNPLANNED, not 0% utilized-and-fine.
- **State the period and the capacity basis.** 90% of a 176h month ≠ 90% of a holiday-shortened one; name the working-day count.
- **> 100% is a red flag, not a badge.** Sustained over-allocation predicts slippage and burnout — surface it as risk, not productivity.
- **Billable is a margin signal, not a health signal.** A 60%-billable analyst may be correctly split to internal work — pair the number with role context.
- **Note estimates.** If capacity excludes leave/holidays you couldn't see, say the utilization is optimistic.

## Output shape

- **Utilization line:** overall utilization % · #over-allocated · #on bench · billable % · idle cost (MMK).
- **Table:** resource/role · capacity h · allocated h · utilization % · billable % · bench h.
- **So-what:** the specific re-allocation or hire/defer call this period. Hand off to `dashboard-pro` for the heatmap, `excel-workbook` for the resourcing plan.

## Worked example

> **City Holdings delivery team, Jul 2026 (176h capacity):**
>
> - **Lead architect at 132%** (232h allocated across 3 projects) → over-allocated, the shared critical path on all three.
> - Retail fit-out crew role at **58%** → ~74h bench × blended 18k MMK/h = **~1.3M MMK idle** this month.
> - Team billable % = 74%.
> - **So what:** shift one of the architect's projects to the under-loaded senior and pull forward a fit-out task to soak the crew bench — recovers schedule risk and idle cost in one move.

## Related

- `project-health` (skill) — the schedule risk that over-allocation causes.
- `milestone-tracking` (skill) — which milestones the overbooked resource gates.
- `ppm-prioritization` (skill) — decide which project the overloaded resource should keep.
