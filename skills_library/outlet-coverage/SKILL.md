---
name: outlet-coverage
when: on_intent
description: Numeric & weighted distribution analysis — % of target outlets covered, must-stock (MSL) compliance, and gaps by territory/channel. Shows where Pahtama Group and Premium Distribution reach (or miss) Myanmar outlets and which SKUs aren't on the shelves that matter.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "numeric / weighted distribution", "% of outlets covered / stocking SKU X",
  "must-stock / MSL compliance", "distribution gaps by township or channel", "where are we not present",
  "coverage vs the universe", "which outlets don't carry our must-stock range". Needs: outlet universe /
  target list, active-outlet & billing data, per-outlet SKU stocking (sold-in or audit), outlet sales
  weight, the must-stock list per channel. Produces: numeric & weighted distribution %, MSL compliance,
  and a prioritized gap list by territory.
---

# outlet-coverage

Distribution is destiny in Myanmar FMCG: a brand only sells where it is physically present on the shelf. This
skill measures presence two ways — **numeric distribution** (what share of outlets carry the SKU) and
**weighted distribution** (what share of category *volume* those outlets represent) — checks whether each
outlet stocks the must-stock range it should, and pinpoints the territory and channel gaps where Pahtama or
Premium is absent from outlets that matter. Coverage gaps are lost sales that never even show up as
stockouts, so this is the front line of distribution growth.

## The method
1. **Fix the universe.** The denominator = target outlets (census/target list) per territory×channel. Numeric
   distribution = `outlets stocking the SKU ÷ target outlets`. Weighted distribution = `Σ category-sales of
   stocking outlets ÷ Σ category-sales of all target outlets`.
2. **Active vs covered vs stocking.** Distinguish outlets *visited*, outlets *billing* (bought anything), and
   outlets *stocking a specific SKU/range* — coverage growth needs the right one.
3. **Must-stock (MSL) compliance.** Per outlet, `MSL_compliance = must-stock SKUs present ÷ must-stock SKUs
   for that channel`. Roll up by outlet-tier, channel, territory.
4. **Gap analysis.** List uncovered / low-MSL outlets, ranked by their sales weight (a big grocery gap beats
   many tiny betel-shop gaps). Split into never-covered (route/coverage gap → `route-to-market`) vs covered-but-not-stocking (sell-in gap).
5. **Prioritize.** Target the highest-weight gaps and the must-stock misses first; quantify the coverable
   upside (`gap outlets × analogue-outlet off-take × price`).

## Interpretation rules (guardrails)
- Real numbers only; a coverage % is meaningless without a stated **universe/denominator** — always name it and its source/as-of date.
- **Weighted ≫ numeric matters:** 40% numeric but 75% weighted means you're in the big outlets and missing the long tail — say which gap to chase.
- State the **period**; a stocking flag from a 3-month-old audit is not "now".
- Handle zero-sales / never-visited outlets explicitly — an outlet not in the universe isn't a gap; an in-universe never-covered outlet is.
- Don't count a single-unit one-off purchase as "stocking" — use a sustained-presence threshold and state it.
- Coverable upside is an estimate (analogue-based) — give a range, not false precision.

## Output shape
- **Headline:** numeric & weighted distribution % for the SKU/range + overall MSL compliance, vs target.
- **Tables:** by territory×channel — numeric %, weighted %, MSL %, gap-outlet count, weighted upside (MMK).
- **Chart:** numeric-vs-weighted by territory; MSL compliance heat by channel (hand to `visualization-builder`).
- **So-what:** the top-priority gap outlets and must-stock misses; hand coverage/route gaps to `route-to-market`, rep accountability to `distributor-scorecard`, exec brief to `pdf-report`.

## Worked example
> **User:** "What's our must-stock coverage for the noodle range in Sagaing grocery outlets, and where are the gaps?"
>
> Universe = 1,240 target grocery outlets. Numeric distribution 58% (715 stocking any noodle SKU), weighted
> **74%** — present in the big outlets, thin in the tail. MSL compliance 61% (avg 4.9 of 8 must-stock SKUs).
> Biggest gap: 210 covered-but-not-full-MSL outlets missing the 2 premium SKUs, ≈ **34M MMK/month** coverable
> upside; plus 118 never-covered outlets (a route gap).
>
> **So what:** this is mostly a sell-in problem, not a route problem — drive the 2 premium must-stock SKUs
> into the 210 high-weight partial outlets (fast MMK), and hand the 118 uncovered outlets to `route-to-market`
> for a coverage route. Set the MSL target into rep KPIs via `distributor-scorecard`.

## Related
- `route-to-market` (skill) — closes never-covered gaps by adding/rebalancing routes and channels.
- `distributor-scorecard` (skill) — makes distributors/reps accountable for coverage & MSL targets.
- `stockout-oos` (skill) — once an outlet stocks the SKU, tracks whether it stays on-shelf.
