---
name: project-budget
when: on_intent
description: Compares budget vs actual spend for City Holdings projects and forecasts cost-at-completion (EAC) so overruns surface while there's still time to act. The PMO's money lens — commitments, burn rate, and where the year is heading, in MMK.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "are we over/under budget / budget vs actual / how much is left /
  cost forecast / EAC / will we finish within budget / burn rate". Needs per-project budget (BAC),
  actual spend to date, committed/PO amounts, and % complete. Produces a budget-vs-actual table
  with variance and cost-at-completion forecast in MMK.
---

# project-budget

A project is "on budget" right up until the month it isn't — because the overrun was baked into a
burn rate no one extrapolated. This skill closes that gap: it compares committed and actual spend to
the baseline, then projects where the project lands at completion (EAC), so City Holdings can reallocate
or re-approve while the number is still a forecast, not a fait accompli.

## The method

1. **Assemble the ledger** — per project: BAC (budget at completion), actual spend to date (AC), open commitments/POs, and % complete. All MMK.
2. **Variance to date** — budget variance = planned-to-date − AC (MMK and %). Negative = over budget so far.
3. **Committed position** — committed = AC + open POs; compare to BAC to catch projects already contractually over before more invoices land.
4. **Earned-value cost efficiency** — CPI = EV / AC where EV = %complete × BAC. CPI < 1 = burning faster than delivering.
5. **Forecast at completion** — EAC = BAC / CPI (burn-rate method), or EAC = AC + (BAC − EV) if the remainder is expected at plan rate. State which. VAC (variance at completion) = BAC − EAC.
6. **Rank** — largest projected overrun (VAC) and largest committed-over-budget first.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent a % complete to make EAC work — no % complete means EAC is UNFORECASTABLE, say so.
- **State the period and method.** EAC by CPI-extrapolation vs remaining-at-plan give different answers; always name which and the as-of date.
- **Commitments count.** Spend-to-date can look fine while open POs have already blown the budget — report the committed position, not just invoiced actuals.
- **Under-spend can be bad.** Spending 40% at 70% complete may mean work isn't happening, not savings — pair budget variance with schedule/%complete.
- **Note estimates.** A forecast EAC is not a re-baseline; label it and don't overwrite the approved BAC.

## Output shape

- **Budget line:** total BAC · AC · committed · forecast EAC · VAC (MMK, over/under) · worst project.
- **Table:** project · BAC · AC · committed · %complete · CPI · EAC · VAC.
- **So-what:** which project needs a change-request or re-approval, and the MMK ask. Hand off to `excel-workbook` for the cost sheet, `pdf-report` for the finance review.

## Worked example

> **City Holdings — "Cold-Chain Warehouse Upgrade", as of Jun 2026:**
>
> BAC 900M MMK. AC 620M, open POs 210M → committed **830M (92% of budget) at 60% complete**.
> - EV = 60% × 900 = 540M → CPI = 540/620 = **0.87**.
> - EAC = 900 / 0.87 = **1.03Bn MMK → VAC = −133M (15% over).**
> - **So what:** at current burn the upgrade finishes ~133M over, and 92% of budget is already committed with 40% of work left — raise a change request now; there is no slack to absorb the remaining scope.

## Related

- `project-health` (skill) — CPI/SPI context around the cost number.
- `portfolio-analysis` (skill) — rolls project overruns into portfolio value-at-risk.
- `ppm-prioritization` (skill) — whether an over-budget project still merits continued funding.
