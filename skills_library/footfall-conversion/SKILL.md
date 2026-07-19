---
name: footfall-conversion
when: on_intent
description: Footfall-to-transaction funnel for retail — turn door-counter traffic into conversion rate, tie it to average basket, and compare traffic vs sales by store and daypart at City Mart / Ocean. Pick it for "conversion rate", "footfall vs sales", "why is traffic up but sales flat", "basket vs traffic", "daypart performance".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks about conversion rate, footfall vs sales, traffic-to-transaction
  funnel, or performance by daypart/hour. Needs footfall counts (store, timestamp/daypart) joined
  to transactions and sales for the same store-period. Produces a conversion + basket funnel by
  store and daypart with a staffing/merchandising recommendation.
---

# footfall-conversion

Traffic through the door is only potential — sales happen when a visitor converts to a transaction and fills a basket. The funnel footfall → transactions → basket value shows exactly where a store leaks: too few people (a marketing/catchment problem), too few of them buying (a conversion problem — queues, availability, service), or small baskets (a merchandising problem). For City Mart and Ocean, reading conversion by daypart tells managers when to add tills and staff, and whether a soft day was a traffic or a conversion miss.

## The method
1. **Align the grain.** Join footfall to transactions on store + time bucket (day, or better daypart/hour). Footfall must be entries, de-duplicated for re-entries and staff where the counter supports it.
2. **Conversion rate** = transactions ÷ footfall, per store and per daypart. This is the core funnel metric — the share of visitors who buy.
3. **Basket value** = net sales ÷ transactions (average transaction value). Sales = footfall × conversion × basket — decompose any sales change into these three.
4. **Daypart profile.** Bucket into open/morning/lunch/afternoon/evening/close; compute conversion and basket per bucket to expose queue-driven conversion dips at peak and low-conversion quiet hours.
5. **Traffic vs sales read.** Compare footfall trend against sales trend for the store-period: traffic up + sales flat = conversion or basket leak; traffic down + conversion steady = a catchment/marketing issue, not a store-execution one.

## Interpretation rules (guardrails)
- **Conversion = transactions ÷ footfall.** Both from the same store and same period — a mismatched window (till day vs counter day, timezone offset) silently breaks the ratio. State the alignment.
- **Real numbers only.** Exclude returns/voids from transactions; strip staff and re-entry counts from footfall where possible; drop hours the store was closed. Weight multi-store or multi-day rollups by footfall, not a simple average of rates.
- **Decompose before diagnosing.** sales = footfall × conversion × basket — never attribute a sales move to "traffic" without checking whether conversion or basket actually moved.
- **Minimum sample.** Need >=30 transactions in a bucket before quoting a conversion rate; thin late-night dayparts are noisy — aggregate them.
- **Counter quality caveat.** If footfall is a proxy (e.g. Wi-Fi, entry beam) state it; a mis-calibrated counter makes conversion look absurdly high/low — sanity-check against typical grocery conversion.

## Output shape
- **Funnel KPIs:** footfall, transactions, conversion %, avg basket (MMK), sales — per store and total.
- **Daypart table:** daypart · footfall · txns · conversion % · basket · sales, with the peak-hour conversion dip highlighted.
- **Traffic-vs-sales verdict:** which lever (traffic / conversion / basket) drove the period change.
- **So-what:** staffing and merchandising actions by daypart. Hand off to `dashboard-pro` for an interactive funnel/daypart view, or `excel-workbook` / `pdf-report` for the ops pack.

## Worked example
> **Ocean hypermarket, one branch, last 4 weeks.** Footfall 268,000, transactions 61,600 → **conversion 23.0%**, basket MMK 34,500. Daypart split: lunch (12-2) footfall peaks but conversion drops to **17%** (vs 25% mid-morning) — long till queues; evening basket is 22% larger than morning.
> **Decision:** the store isn't short of traffic, it leaks conversion at lunch — open 3 extra tills 11:30-14:00 and push grab-and-go near the entrance. A 17%→22% lunch conversion recovery is ~MMK 40m/month at the current basket, far cheaper than buying more footfall. The evening basket strength says protect fresh/chilled availability into late trade.

## Related
- `store-comparison` — benchmark this store's conversion against its like-for-like cohort.
- `market-basket` — lift the basket half of the funnel via adjacencies.
- `promo-effectiveness` — check whether a footfall spike was a promo and whether it converted.
