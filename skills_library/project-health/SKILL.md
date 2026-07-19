---
name: project-health
when: on_intent
description: Scores the health of a single project or a set of projects on schedule, cost, and scope using RAG status plus earned-value SPI/CPI. The PMO lens for City Holdings — turns a status deck into a defensible on-track / at-risk / off-track call.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "is project X on track / red-amber-green status / are we over
  budget / behind schedule / SPI / CPI / project scorecard". Needs planned vs actual dates,
  planned vs actual cost, and % complete per project. Produces a per-project health scorecard
  (RAG + SPI + CPI + variance) with a one-line so-what and the single worst driver.
---

# project-health

A project deck full of green dots hides the two projects that will blow the year. This skill grades
each project the same way every time — schedule and cost variance against an earned-value baseline —
so "on track" means SPI and CPI ≥ 1, not a project manager's optimism. It is the PMO's trust gate
before any portfolio roll-up or steering-committee pack.

## The method

1. **Assemble the baseline** — per project: planned value curve (PV = budgeted cost of work
   scheduled to date), actual cost (AC = spent to date), and % complete. Earned value EV = %complete × BAC (budget at completion).
2. **Schedule performance** — SPI = EV / PV. SPI < 1 = behind schedule. Schedule variance SV = EV − PV (MMK).
3. **Cost performance** — CPI = EV / AC. CPI < 1 = over budget. Cost variance CV = EV − AC (MMK).
4. **RAG rule** — Green: SPI ≥ 0.95 AND CPI ≥ 0.95. Amber: either in [0.85, 0.95). Red: either < 0.85, or a hard milestone already breached.
5. **Forecast** — EAC = BAC / CPI (cost to finish at current burn efficiency); flag projects where EAC − BAC > tolerance.
6. **Rank the risk** — sort by worst-of(SPI, CPI); surface the top offenders, not the whole list.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Never invent a % complete or a cost — if % complete is missing, mark the project UNSCORED, don't assume 50%.
- **State the period.** Every SPI/CPI is as-of a date; a stale actual makes a red project look green.
- **SPI recovers near the end.** As a project finishes, EV→PV so SPI→1 even if it was late — trust milestone slippage over SPI in the last 10%.
- **Cost and schedule are independent.** A project can be on-budget and badly late (CPI 1.0, SPI 0.7) — report both, never a single blended score.
- **Note estimates.** If EAC uses a simple CPI extrapolation, say so; don't present it as a re-baselined forecast.

## Output shape

- **Health line:** per project — RAG · SPI · CPI · EAC vs BAC · worst driver.
- **Scorecard table:** project · %complete · SV (MMK) · CV (MMK) · SPI · CPI · status.
- **So-what:** which 1-2 projects need intervention this week and why. Hand off to `dashboard-pro` for the RAG board, `pdf-report` for the steering pack.

## Worked example

> **City Holdings — "Yangon Store Rollout (Q3)" as of 30 Jun 2026:**
>
> BAC 480M MMK, %complete 55% → EV 264M. PV 312M, AC 300M.
> - SPI = 264/312 = **0.85 (AMBER→RED boundary)** · CPI = 264/300 = **0.88 (over budget)**
> - EAC = 480 / 0.88 = **545M MMK → 65M over budget.**
> - **So what:** the rollout is ~6 weeks behind and trending 14% over. Fit-out labour is the driver — escalate before the 4 remaining store openings inherit the same overrun.

## Related

- `milestone-tracking` (skill) — the slippage detail behind a red SPI.
- `project-budget` (skill) — the budget-vs-actual and EAC deep dive.
- `portfolio-analysis` (skill) — rolls these scores up across the programme.
