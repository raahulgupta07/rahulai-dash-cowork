---
name: distributor-scorecard
when: on_intent
description: Rank distributors and sales reps on a weighted scorecard — sales & growth, coverage & MSL, returns/damages, credit/collections and fill rate — to spot under-performers and best-practice leaders across Pahtama Group and Premium Distribution's Myanmar network.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "rank the distributors / reps", "distributor scorecard", "who's
  under-performing", "best and worst distributors by growth / coverage / returns", "credit & collection
  performance", "fill rate by distributor", "which reps to coach or reward". Needs: per-distributor(/rep)
  primary & secondary sales, targets, coverage/MSL (from `outlet-coverage`), returns/damages, receivables
  & credit terms, order fill rate. Produces: a weighted composite score, tier ranking, and a
  strengths/weaknesses + action per distributor.
---

# distributor-scorecard

Pahtama and Premium reach the Myanmar market through a network of distributors and their field reps, and the
network is only as strong as its weakest link. A distributor can post big primary sales while quietly failing
on the things that build the brand — thin outlet coverage, missing must-stock SKUs, high returns, slow
collections, poor fill rate. This skill scores every distributor and rep on a balanced, weighted scorecard so
management sees past headline sales to the real performers, spots the under-performers to coach or replace,
and lifts the whole network to the best-in-class benchmark.

## The method
1. **Assemble the metrics per distributor (and rep).** Sales vs target (achievement %), YoY growth,
   numeric/weighted coverage & MSL (from `outlet-coverage`), returns/damages rate, credit health (DSO /
   overdue %), order fill rate, and secondary-vs-primary sell-through (are they pushing stock or dumping it).
2. **Normalize.** Scale each metric 0–100 (percentile or min-max within the peer set); invert cost metrics
   (returns, DSO — lower is better). State the direction of each.
3. **Weight & composite.** Weighted score, e.g. sales-achievement 25%, growth 15%, coverage/MSL 20%,
   returns 10%, credit/collections 15%, fill rate 15% — state the weights; make them tunable.
4. **Tier & rank.** Sort into tiers (A/B/C or star–watch–at-risk). Flag under-performers (low composite) and
   the mismatches (high sales but weak coverage/credit — a hidden risk).
5. **Diagnose & act.** Per distributor, name the 1–2 weakest levers and the specific action (coverage drive,
   returns audit, credit hold, coaching, incentive re-tier, or exit).

## Interpretation rules (guardrails)
- Real numbers only; a distributor missing a metric (no coverage feed) is scored on available levers with the gap stated — never impute a fake value.
- **Sales alone is not performance** — always net growth, coverage, returns and credit; the whole point is to catch the high-sales/high-risk distributor.
- State the **period** and that comparisons are like-for-like (same window, same territory type); don't rank a 6-month-old distributor against a 5-year one without noting tenure.
- Make **weights explicit and defensible** — the ranking flips with the weights, so show them and offer a sensitivity view.
- Small-base distributors show extreme growth % — cap or footnote so a tiny fast-grower doesn't top a large steady one spuriously.
- Returns/credit thresholds should reflect channel norms (wholesale runs different terms than modern-trade); don't apply one bar.

## Output shape
- **Headline:** top and bottom distributors by composite, and the count flagged at-risk.
- **Scorecard table:** per distributor — each metric (value + 0–100), weighted composite, tier, rank Δ vs last period.
- **Chart:** composite ranking bar; sales-vs-coverage (or sales-vs-credit) scatter to expose mismatches (hand to `visualization-builder`).
- **So-what:** the specific action per under-performer and the best-practice to replicate from the leaders; coverage fixes → `outlet-coverage`, route economics → `route-to-market`, exec brief → `pdf-report`, tracking model → `excel-workbook`.

## Worked example
> **User:** "Rank our Upper Myanmar distributors and tell me who's at risk."
>
> 14 distributors scored. Leader — Mandalay-Central, composite **88** (sales 112% of target, +18% YoY,
> weighted coverage 79%, returns 1.2%, DSO 22 days). At-risk — Monywa-North, composite **41**: strong
> primary sales (104% of target) but weighted coverage only 48%, returns **6.1%**, DSO **58 days** and
> overdue 31% — a classic load-the-distributor pattern with real credit exposure.
>
> **So what:** put Monywa-North on a credit hold + returns audit and a coverage drive on the top 40 missed
> weighted outlets before extending more stock; replicate Mandalay-Central's route discipline network-wide.
> Feed the coverage target to `outlet-coverage` and rep-level detail to `route-to-market`.

## Related
- `outlet-coverage` (skill) — supplies the coverage & MSL inputs and receives the accountability targets.
- `route-to-market` (skill) — the rep/route efficiency layer beneath distributor performance.
- `recommend-actions` (skill) — turns the scorecard gaps into a prioritized action list per distributor.
