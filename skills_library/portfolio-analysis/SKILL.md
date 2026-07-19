---
name: portfolio-analysis
when: on_intent
description: Analyses the shape of City Holdings' project portfolio — mix by type/business unit, invested value, and risk balance — so the PMO can see whether the book is over-concentrated or starved of strategic bets. The programme-level lens above single-project health.
version: 1
scope: org
category: Project & Facilities
when_to_use: >
  ON INTENT when the user asks "how is our portfolio split / where is our money going / are we
  too concentrated / value at risk / portfolio mix by business unit". Needs a project list with
  type/business-unit, budget/spend, status, and a risk or health flag per project. Produces a
  portfolio mix + value-at-risk view with concentration and balance findings.
---

# portfolio-analysis

Individual projects can each look fine while the portfolio is dangerously lopsided — 80% of capital in
one business unit, or every project a "keep the lights on" build and nothing strategic. This skill
steps back from single-project health to grade the whole book: where the money is, how much of it is
at risk, and whether the mix matches City Holdings' intent.

## The method

1. **Segment the book** — group projects by dimension: business unit (retail / property / F&B / logistics), project type (growth / maintenance / compliance / transformation), and stage.
2. **Value by segment** — sum total budget (BAC) and spend-to-date (MMK) per segment; compute each segment's share of total portfolio value.
3. **Concentration** — flag any single segment > 40% of portfolio value (concentration risk); compute a simple Herfindahl-style share-of-squares if a single number is wanted.
4. **Value at risk** — VaR = Σ (BAC of projects flagged Red/at-risk). Express as MMK and as % of total portfolio value.
5. **Balance check** — share of value in growth/strategic vs maintenance/compliance; a healthy book carries deliberate strategic weight, not 95% run-the-business.
6. **Rank** — largest segments, largest at-risk exposures, and the emptiest strategic buckets.

## Interpretation rules (guardrails)

- **Real numbers only, MMK.** Don't invent a project's business unit or risk flag — unclassified projects go to an explicit "Unassigned" bucket, never silently spread.
- **State the period and the population.** "Portfolio" must name which projects are in scope (active only? incl. pipeline?) and the as-of date.
- **Value ≠ count.** 30 tiny compliance projects and 2 huge builds — report both count-mix and value-mix; they tell different stories.
- **At-risk value is the headline.** A balanced mix with 35% of value Red is still a crisis — lead with VaR.
- **Note estimates.** Pipeline/unapproved budgets are softer than committed spend; label them.

## Output shape

- **Portfolio line:** total value (MMK) · #projects · value-at-risk (MMK, %) · most-concentrated segment.
- **Mix tables:** value + count by business unit and by type, with % share.
- **So-what:** the one concentration or balance decision for the investment committee. Hand off to `dashboard-pro` for the treemap/mix board, `pdf-report` for the committee pack.

## Worked example

> **City Holdings portfolio, active projects, as of Q2 2026:**
>
> Total BAC 6.2Bn MMK across 41 projects.
> - Retail = **3.9Bn (63%)** → concentration flag (> 40%). Property 1.5Bn, F&B 0.5Bn, Logistics 0.3Bn.
> - Value at risk (Red projects) = **880M MMK = 14%** of the book, 6 of which are in Retail.
> - Strategic/growth = only 22% of value; 71% is maintenance/compliance.
> - **So what:** the book is retail-heavy and light on strategic bets, and most at-risk value sits in the same over-weight unit — diversify the next funding round and ring-fence the 6 Retail reds.

## Related

- `ppm-prioritization` (skill) — score which projects to fund/defer to rebalance the mix.
- `project-health` (skill) — the per-project RAG/SPI/CPI feeding the at-risk value.
- `project-budget` (skill) — committed vs pipeline spend behind the value figures.
