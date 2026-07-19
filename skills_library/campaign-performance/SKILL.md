---
name: campaign-performance
when: on_intent
description: Marketing campaign performance analysis for City Holdings retail — uplift, reach, frequency and engagement of a City Mart / City Care / Seasons campaign measured against a baseline, not gross totals. Pick it for "did the campaign work", "campaign reach", "engagement rate", "how many extra sales did the promo campaign drive".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how a marketing campaign performed — reach, frequency,
  engagement, or incremental sales uplift for a City Mart / Ocean / City Care / Seasons
  campaign. Needs the campaign calendar (channel, audience, dates, spend), exposure/impression
  logs and sales-or-loyalty data spanning pre/during/post. Produces a reach-engagement-uplift
  readout with a scale/repeat/kill call.
---

# campaign-performance

A campaign that "reached a million people" tells you nothing until you know how many of them were *new* eyeballs, how often each saw it, whether they engaged, and how many extra baskets it actually drove. For a conglomerate running always-on retail campaigns across four banners and a loyalty base, separating true incremental impact from activity theatre is what stops the marketing budget from paying for sales that would have happened anyway.

## The method
1. **Reach & frequency.** Reach = unique people exposed at least once; frequency = total impressions ÷ reach. State the audience denominator (loyalty base, city, target segment) — reach % is meaningless without it.
2. **Engagement.** engagement rate = engaged actions (clicks, redemptions, store visits with the offer) ÷ impressions (or ÷ reach for a per-person view). Report the numerator you used; a click and a redemption are not the same act.
3. **Baseline.** Expected sales/visits without the campaign = the target segment's average in a clean pre-period (same weekday/season mix). State the window.
4. **Incremental uplift.** incremental = actual − baseline; with a holdout (matched unexposed customers) use incremental = actual − (baseline × holdout_ratio) to strip seasonality/traffic. This is the honest number, not gross lift.
5. **Cost efficiency.** CPM = spend ÷ (impressions/1000); cost per engagement = spend ÷ engaged actions; cost per incremental basket = spend ÷ incremental transactions. All in MMK.

## Interpretation rules (guardrails)
- **Incremental, never gross.** "Reached 1.2m, sold 40k" is not a result — report uplift net of baseline and, where a holdout exists, net of it.
- **Reach needs a denominator and a dedup.** Count unique people, not impressions; always state the population reach is a % of.
- **Watch frequency waste.** Very high frequency on a small reach = spending to re-hit the same people; flag it.
- **Real numbers only; MMK; state the period.** Exclude bots/internal traffic and non-participating stores; align equal trading-day counts pre/during/post.
- **Minimum sample.** Need a real holdout or ≥2 clean pre-weeks before quoting incrementality; thin campaigns are indicative only.

## Output shape
- **Reach KPIs:** reach (unique), reach %, frequency, impressions.
- **Engagement KPIs:** engaged actions, engagement rate, redemptions.
- **Uplift line:** baseline · actual · incremental units & % · incremental transactions.
- **Efficiency line:** spend (MMK) · CPM · cost per engagement · cost per incremental basket.
- **So-what:** scale / adjust / kill. Hand off to `dashboard-pro` for a campaign scorecard, or `excel-workbook` / `pdf-report` for the review deck.

## Worked example
> **City Care "Skin & Sun" campaign, loyalty push + in-store, 2 weeks.**
> Reach 214,000 of the 1.6m active loyalty base (13%), frequency 3.1. Engagement 5.7% (12,200 redemptions). Baseline SPF/skincare 3,100 units/wk → actual 5,400/wk; matched holdout rose 4% on seasonality → **incremental ≈ 2,180 units/wk**. Spend MMK 24m → cost per incremental basket MMK ~7,900.
> **Decision:** healthy engagement but frequency 3.1 on only 13% reach means over-hitting a narrow group — widen the audience and cap frequency at 2 before repeating; the incrementality is real, so scale reach not frequency.

## Related
- `promo-effectiveness` — SKU-level promo uplift/ROI once the campaign drove a specific discount.
- `marketing-roi` — turn this uplift into MROI (incremental margin ÷ spend).
- `footfall-conversion` — whether the extra store visits converted to baskets.
