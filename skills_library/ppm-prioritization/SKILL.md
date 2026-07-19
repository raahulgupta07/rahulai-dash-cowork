---
name: ppm-prioritization
when: on_intent
description: Scores and ranks City Holdings' projects (and pipeline requests) by value, effort, and strategic fit so the PMO can fund the right work and defer the rest. The project-portfolio-management lens for capital and capacity allocation decisions.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "which projects should we fund / prioritize / rank these projects /
  value vs effort / what to cut / strategic fit / where to put the budget". Needs per-project value
  (financial or scored), effort/cost, and a strategic-fit input. Produces a ranked priority list with
  a value/effort quadrant and a fund/defer recommendation.
---

# ppm-prioritization

Every business unit's project is "critical" — so a flat wish-list guarantees the loudest sponsor wins,
not the highest-value work. This skill imposes one consistent scoring frame across City Holdings'
project book: value, effort, and strategic fit combined into a single comparable priority score, so
funding and capacity go to the work that actually moves the group, and low-value effort is deferred on
evidence, not politics.

## The method

1. **Normalise inputs** — per project: value (NPV/expected benefit in MMK, or a 1–5 business-value score), effort (cost + delivery months + scarce-resource demand), strategic fit (1–5 vs stated group priorities).
2. **Value/effort ratio** — priority index = value / effort (higher = more return per unit of scarce capacity). Rank descending.
3. **Weighted score (optional)** — score = w₁·value + w₂·strategic-fit − w₃·effort − w₄·risk, weights stated up front and held constant across all projects.
4. **Quadrant** — plot value vs effort: Quick Wins (high value / low effort) · Big Bets (high / high) · Fill-ins (low / low) · Money Pits (low value / high effort).
5. **Capacity fit** — walk the ranked list against the available budget/FTE envelope; the fund line falls where cumulative effort exhausts capacity.
6. **Recommend** — Fund / Defer / Drop, with the Money-Pit and below-the-line projects named explicitly.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent a benefit to justify a favourite — a project with no quantified value is scored on strategic fit alone and flagged as unquantified.
- **State the weights and the period.** A ranking is only defensible if the scoring rule is fixed before scoring; publish the weights and the capacity envelope.
- **Value ≠ cost.** A cheap project isn't automatically a priority — the ratio, not raw cost, drives rank.
- **Strategic fit can override the math.** A mandatory compliance project ranks regardless of ratio; label must-do items so they aren't scored away.
- **Note estimates.** Pipeline benefits and effort are softer than in-flight actuals; mark them and don't present the ranking as precise beyond its inputs.

## Output shape

- **Priority line:** #fund vs #defer at current capacity · top Quick Win · worst Money Pit.
- **Ranked table:** project · value (MMK/score) · effort · strategic fit · priority index · fund/defer.
- **So-what:** the fund line and the specific defer/drop calls for the investment committee. Hand off to `dashboard-pro` for the value/effort quadrant, `pdf-report` for the funding pack.

## Worked example

> **City Holdings FY27 project requests (capacity 2.0Bn MMK):**
>
> - "Self-checkout rollout" — benefit 640M / effort 180M → **index 3.6 (Quick Win)** → Fund.
> - "New ERP migration" — benefit 1.1Bn / effort 1.4Bn, strategic fit 5 → **Big Bet** → Fund (strategic).
> - "Legacy kiosk refresh" — benefit 90M / effort 520M → **index 0.17 (Money Pit)** → Defer.
> - **So what:** funding the two high-index items plus the strategic ERP exhausts the 2.0Bn envelope; the kiosk refresh and three sub-1.0 index requests fall below the line — defer them to FY28 rather than thin every project.

## Related

- `portfolio-analysis` (skill) — the mix these fund/defer calls are trying to rebalance.
- `project-budget` (skill) — the effort/cost side of the score.
- `resource-utilization` (skill) — whether capacity actually exists for the funded list.
