---
name: online-vs-offline
when: on_intent
description: Online vs offline channel analysis for City Holdings — digital channel share, and whether online sales cannibalise or halo City Mart store sales. Pick it for "online vs offline", "channel share", "is online cannibalising stores", "digital share of sales", "halo effect", "online eating into store sales".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about online vs offline/store channel share, digital share of
  total sales, or whether online growth is cannibalising or lifting (halo) store sales. Needs
  channel-tagged sales (online/app/store) over time, ideally by store catchment and with a
  unified customer id for the cannibalisation cut. Produces channel-share trend and a
  cannibalisation-vs-halo verdict in MMK.
---

# online-vs-offline

As City Holdings' online store and app grow, the board's real question isn't "how big is online?" but "is online GROWING the business or just moving store sales onto a screen?". This skill measures the digital share of sales and its trend, then tests the harder question — cannibalisation (online sales that would have happened in-store anyway) versus halo (online presence that lifts store sales, or vice versa). It keeps channel-growth cheerleading honest with a net-incrementality read.

## The method
1. **Channel share** = channel sales ÷ total sales (MMK), for online-web, app, and store, tracked over time. Digital share = (online + app) ÷ total. Report level and trend.
2. **Like-for-like base.** Compare growth on a consistent store/period base (exclude new stores/new online regions) so mix changes don't masquerade as channel shift.
3. **Cannibalisation test.** For catchments where online launched/grew, compare store-sales trend vs matched control catchments without the online change. Cannibalisation = store decline attributable to online; net incremental online = online sales − cannibalised store sales.
4. **Halo test.** Check the reverse: do customers who start shopping online spend MORE in total (online + store combined) than before, or than matched non-online customers? A positive total-wallet lift = halo.
5. **Net verdict (MMK).** Total channel-shift value = incremental online + halo − cannibalisation. State whether digital is additive, neutral, or substitutive for the period.

## Interpretation rules (guardrails)
- **Real numbers only; MMK; state period & base.** Always quote like-for-like; a raw channel-share jump can be new stores or new online regions, not a behaviour shift.
- **Cannibalisation needs a control.** No matched control catchment/customer group = you cannot separate cannibalisation from underlying trend — say "directional" and don't put a hard MMK on it.
- **Don't double-count the customer's wallet.** An omnichannel customer's online and store spend are the same wallet; net incrementality is about TOTAL spend, not summing channels.
- **Attribute correctly.** A store sale near an online pickup isn't automatically "online-driven"; a store decline isn't automatically cannibalisation — rule out seasonality and macro first.
- **Minimum sample.** Enough catchments/customers per arm for a stable comparison; flag thin arms.

## Output shape
- **Share trend:** channel · MMK · share % · YoY/period growth, with digital-share line.
- **Cannibalisation vs halo:** matched test result — store impact, incremental online MMK, halo MMK, net verdict.
- **Catchment cut:** where online is additive vs substitutive.
- **So-what:** whether to push digital harder (additive) or manage the store/online balance (substitutive). Hand off to `omnichannel`, `store-comparison`, `dashboard-pro`, or `pdf-report`.

## Worked example
> **City Holdings, last 12 months, like-for-like.** Digital share rose from 9% to **14%** of MMK sales. In 20 catchments where app+delivery expanded, store sales grew **+2%** vs matched controls **+4%** — a ~2pt drag ⇒ some cannibalisation. But those catchments' *total* customer wallet (store + online) grew **+7%** vs controls +4%, and online customers' store visits held.
> **Decision:** online is mostly additive, not a store-killer — the 2pt store drag is outweighed by a 3pt total-wallet halo, so net digital is incremental MMK. Keep scaling digital, but stop reporting channel share as if store loss were pure cannibalisation; the right KPI is total customer wallet, which is up. Watch the drag in the highest-overlap catchments and protect store fresh/impulse ranges online can't replicate.

## Related
- `omnichannel` — the cross-channel customer behaviour underneath the shift.
- `store-comparison` — like-for-like store benchmarking for the control base.
- `digital-adoption` — the pace of the digital share shift.
