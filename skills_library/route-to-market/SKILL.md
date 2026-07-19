---
name: route-to-market
when: on_intent
description: Distribution coverage & efficiency analysis — which channels/routes reach which outlets, drop size, visit productivity and cost-to-serve. Optimizes how Pahtama Group and Premium Distribution physically get FMCG to Myanmar outlets across van-sales, pre-sell and wholesale routes.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "which routes / channels serve which outlets", "drop size per visit",
  "cost-to-serve by route or channel", "route productivity / visits per day", "are we serving small
  outlets profitably", "wholesale vs direct vs van-sales mix", "which routes to merge / re-balance".
  Needs: route master (outlet→route→rep), visit/call logs, order lines & value per drop, delivery/serving
  cost inputs, channel tags. Produces: coverage & efficiency by route/channel with cost-to-serve and a
  re-routing / channel-shift recommendation.
---

# route-to-market

Getting a carton from the DC to a betel-shop in a delta township is where distribution economics are won or
lost. Pahtama and Premium reach tens of thousands of Myanmar outlets through a mix of channels — direct
van-sales, pre-sell then deliver, and wholesale drop-shipment — each with a different drop size and
cost-to-serve. This skill maps which routes and channels actually reach which outlets, measures how
productive each visit is, and computes what it costs to serve a drop — so tiny unprofitable drops get shifted
to wholesale, dense routes get tightened, and rep time lands where the value is.

## The method
1. **Map the network.** Join outlets → routes → reps → channels. Coverage per route = active outlets ÷
   assigned outlets; strike rate = ordering visits ÷ total visits.
2. **Drop size & productivity.** Drop size = order value (or units) per productive call. Rep productivity =
   productive calls ÷ calls-per-day; visits/day; distance or outlets per route.
3. **Cost-to-serve.** `cost_to_serve = (rep_time_cost + vehicle/fuel + delivery + admin) allocated per drop`.
   Per-drop margin = `gross_margin_on_order − cost_to_serve`. Aggregate by route, channel, outlet-tier.
4. **Find the inefficiency.** Small-drop outlets whose cost-to-serve exceeds their margin (serve-at-a-loss);
   low-strike-rate routes (wasted visits); overlapping routes; over-long routes with few drops.
5. **Recommend the shift.** Move loss-making small drops to wholesale/lower-frequency; merge sparse routes;
   re-balance outlet load per rep; raise visit frequency only where drop-size×margin justifies it.

## Interpretation rules (guardrails)
- Real numbers only; exclude zero-order "phantom visits" from drop-size averages (they crush the mean) but count them in strike rate.
- State the **period** (visits and cost over the same window) and the cost basis (what's in cost-to-serve).
- Don't judge a route on revenue alone — a high-revenue route can be unprofitable if cost-to-serve is high; always net the two.
- Handle outlets with no visits (uncovered) via `outlet-coverage`, not as zero-drop routes here.
- A tiny-drop outlet isn't automatically "cut it" — check strategic value (must-stock presence, new-outlet ramp) before recommending drop.
- Cost-to-serve allocation is an estimate — state the method; don't present allocated overhead as exact.

## Output shape
- **Headline:** overall cost-to-serve % of sales, avg drop size, and the count of serve-at-a-loss drops.
- **Tables:** by route and by channel — coverage, strike rate, drop size, cost-to-serve, per-drop margin.
- **Chart:** drop-size vs cost-to-serve scatter (loss quadrant highlighted); channel mix (hand to `visualization-builder`).
- **So-what:** the specific re-route / channel-shift moves and their MMK impact; distributor-level view → `distributor-scorecard`, coverage gaps → `outlet-coverage`, exec brief → `pdf-report`.

## Worked example
> **User:** "Which van-sales routes in Ayeyarwady are unprofitable and should move to wholesale?"
>
> 6 of 18 routes have cost-to-serve > gross margin. The worst — Route AY-04, 62 outlets, avg drop **11,000
> MMK**, cost-to-serve **9,800 MMK/drop**, strike rate 48% — serves at ~+400 MMK/drop before overhead, i.e.
> a loss. 340 small betel/tea-shop drops across these routes cost ~**7.2M MMK/month** to serve for ~5.1M
> margin.
>
> **So what:** shift the sub-15,000-MMK-drop outlets on AY-04/07/11 to fortnightly wholesale drop-shipment,
> merge the two sparse northern routes, and redeploy one rep to the high-strike Pathein cluster — net ~+2M
> MMK/month with coverage held. Cross-check must-stock presence in `outlet-coverage` before cutting frequency.

## Related
- `outlet-coverage` (skill) — numeric/weighted distribution and territory gaps that routes must close.
- `distributor-scorecard` (skill) — rolls route/rep efficiency up to distributor performance ranking.
- `stockout-oos` (skill) — when thin route frequency causes shelf gaps, quantifies the lost-sales cost.
