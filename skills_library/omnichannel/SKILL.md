---
name: omnichannel
when: on_intent
description: Cross-channel shopping behaviour for City Holdings — how customers mix online, app, and store, and how BOPIS (buy-online-pickup-in-store) performs. Pick it for "omnichannel", "cross-channel customers", "BOPIS", "click and collect", "online and offline", "do online shoppers also shop in store", "channel mix per customer".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about omnichannel / cross-channel behaviour, customers who use
  more than one channel, BOPIS / click-and-collect performance, or the value of omnichannel vs
  single-channel shoppers. Needs a unified customer id with channel-tagged transactions (online,
  app, store) and, for BOPIS, order-placed vs pickup events. Produces a channel-mix segmentation
  and a BOPIS performance read with the highest-value behaviour flagged.
---

# omnichannel

City Holdings' most valuable shoppers rarely stay in one lane — they order groceries on the app, browse promotions online, and pick up or top-up in a City Mart store. This skill measures how customers combine channels, quantifies whether omnichannel customers are worth more than single-channel ones, and grades BOPIS — the bridge between digital and store. It's the evidence for treating online and store as one business, not two competing ones.

## The method
1. **Tag every transaction to a channel** and roll up to ONE customer id: online-web, app, in-store. Classify each customer as single-channel or omnichannel (≥2 channels in the period). State the id match rate.
2. **Channel-mix segmentation.** Count customers and revenue (MMK) by mix: store-only, online-only, app-only, and multi-channel combinations. Compare spend-per-customer and frequency across segments.
3. **Omnichannel value** = avg MMK revenue (and visits) of multi-channel customers ÷ single-channel. This ratio is the core omnichannel case; also check retention of each segment.
4. **BOPIS funnel.** Orders placed online-for-pickup → picked up (fulfilment rate = picked up ÷ placed), pickup lead time, and incremental in-store spend at pickup (attach rate = pickup visits with an added in-store basket). Compare BOPIS basket vs pure-delivery and pure-store.
5. **Channel migration.** Track customers moving store→online or online→store over time — is the base becoming more omnichannel?

## Interpretation rules (guardrails)
- **Unified id or nothing.** Omnichannel claims live or die on the cross-channel id — state its match rate and treat unmatched transactions as single-channel-unknown, never as proof of single-channel.
- **Real numbers only; MMK; state period.** Report actual customer counts and MMK per segment; don't model omnichannel value you can't observe.
- **Value ratio ≠ causation.** Omnichannel customers spending more may be that heavy shoppers naturally use more channels — say so; don't claim "adding a channel causes 2× spend" without a test.
- **BOPIS attach must be attributed.** Only count added in-store spend that clearly accompanies the pickup visit; don't credit unrelated same-day shopping.
- **Minimum sample.** ≥ ~200 customers in a mix segment before quoting its spend or ratio.

## Output shape
- **Channel-mix table:** segment (store-only / online-only / app-only / multi) · customers · share % · MMK/customer · frequency.
- **Omnichannel premium:** multi-channel vs single-channel revenue and retention ratio.
- **BOPIS read:** orders placed · fulfilment % · avg lead time · attach rate · BOPIS basket MMK vs delivery/store.
- **So-what:** the channel behaviour to encourage and the BOPIS fix. Hand off to `dashboard-pro`, `online-vs-offline` for channel-share/cannibalisation, or `pdf-report`.

## Worked example
> **City Holdings, City Rewards members, last quarter.** Multi-channel members are 22% of the base but **41% of MMK revenue**; they spend **2.1×** a single-channel member and retain far better. BOPIS: 58,000 orders placed, **94% fulfilled**, median 3.5h lead time, and **37%** of pickups add an in-store basket averaging MMK 12,000.
> **Decision:** omnichannel members are disproportionately valuable, so the growth job is migrating single-channel members to a second channel — push app+store BOPIS to store-only members and store top-ups to online-only members. BOPIS already earns incremental store spend (37% attach); expand pickup slots and place high-margin impulse ranges at the pickup counter to lift the attach basket. Treat the 6% unfulfilled as a leak to fix, not a rounding error.

## Related
- `online-vs-offline` — channel share, cannibalisation, and halo.
- `customer-journey` — the cross-touchpoint paths behind the mix.
- `digital-adoption` — how fast the base is going digital.
