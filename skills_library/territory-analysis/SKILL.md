---
name: territory-analysis
when: on_intent
description: Analyze sales territories on potential vs coverage vs actual — is each territory the right size, covered enough, and fairly loaded — so City Holdings' distribution and trade-sales leaders (Pahtama, Premium) balance the map and put rep capacity where the opportunity is.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "analyze our territories", "is the map balanced / fair", "where is potential
  vs coverage", "which territory is under-served / over-loaded", "should we re-cut territories", "white space
  by region". Needs: per-territory outlets/accounts (total universe and covered), potential (market size or
  outlet count), actual sales (MMK), rep assignment/capacity, and visit/coverage data. Produces: a
  potential-vs-coverage-vs-actual view per territory, balance/fairness flags, white-space, and the re-cut or
  redeploy action.
---

# territory-analysis

City Holdings sells through a geographic network — outlets, distributors and key accounts spread across Myanmar. If territories are mis-sized, one rep drowns in a huge patch while another has too little to do, and real opportunity goes untouched. This skill lines up each territory's **potential** (how much market is there), **coverage** (how much of it we actually reach) and **actual sales**, exposes the imbalances, and recommends where to re-cut the map or move rep capacity so effort matches opportunity.

## The method
1. **Size the potential.** Per territory, the addressable universe — outlet/account count or market value (MMK). This is the denominator everything else is judged against.
2. **Measure coverage.** `coverage = active/covered outlets ÷ total outlets` (numeric) and weighted coverage (by outlet value); pull from `outlet-coverage`. Low coverage on high potential = the prize.
3. **Actual vs potential.** `penetration = actual sales ÷ potential`; a territory can have full coverage but low penetration (reaching outlets, under-selling them) — a different fix from under-coverage.
4. **Balance & load.** Compare potential and workload per rep across territories; flag the over-loaded (potential ≫ capacity) and under-loaded. Index each territory to the network median.
5. **Diagnose & act.** Per territory, name whether the gap is coverage, penetration or sizing, and the move — re-cut boundaries, add/redeploy a rep, or a coverage/penetration drive.

## Interpretation rules (guardrails)
- Real numbers only, MMK; state the **period** and that comparisons are like-for-like (same outlet definition, same window); don't fabricate potential — if market data is thin, say the potential is an estimate and how derived.
- **Coverage and penetration are different problems** — never conflate reaching an outlet with selling it enough.
- Normalize before ranking territories — raw sales flatter a big territory; index to potential and to rep count.
- A high-sales territory can still be under-penetrated (big but lazy) — the potential lens catches the hidden headroom.
- Exclude stale/duplicate outlets from the universe; a padded denominator fakes white-space.
- Don't re-cut on one period — confirm the imbalance is structural, not seasonal (e.g. a harvest-region spike).

## Output shape
- **Headline:** the most over-loaded and most under-served territory + total white-space value (MMK).
- **Table:** per territory — potential (MMK/outlets), coverage %, penetration %, actual (MMK), reps, load index.
- **Chart:** potential-vs-actual scatter (bubble = coverage); coverage/penetration bars (hand to `visualization-builder`).
- **So-what:** the re-cut/redeploy recommendation and the white-space to chase; coverage detail → `outlet-coverage`, rep economics → `route-to-market`, quota fairness → `quota-attainment`, tracker → `excel-workbook`.

## Worked example
> **User:** "Is our Delta region territory map balanced?"
>
> 6 territories. Pathein-South holds **34% of regional potential** but one rep at 71% workload — under-served, penetration only **19%** (MMK 240M white-space). Hinthada has 2 reps on **12% of potential** — over-resourced, penetration already 61%.
>
> **So what:** the map is lopsided — move one rep from Hinthada to Pathein-South and re-cut the boundary, or the MMK 240M of Pathein white-space stays untouched while a rep idles next door. Feed the new coverage target to `outlet-coverage`.

## Related
- `outlet-coverage` (skill) — supplies the coverage & MSL inputs this leans on.
- `route-to-market` (skill) — the rep/route economics under the territory design.
- `quota-attainment` (skill) — tests whether quotas match the re-sized territory potential.
