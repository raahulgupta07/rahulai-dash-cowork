---
name: customer-journey
when: on_intent
description: Cross-touchpoint customer journey for City Holdings — the paths shoppers take across web, app, store, and marketplace, and where they drop off between touchpoints. Pick it for "customer journey", "path to purchase", "cross-channel path", "where do customers drop off", "touchpoint sequence", "how do they move from app to store".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about the multi-touchpoint path to purchase, journey/path
  analysis, touchpoint sequences, or drop-off between channels (web → app → store → marketplace).
  Needs an events table with a stable cross-channel customer id, touchpoint/channel, event type,
  and timestamp. Produces the most common journey paths, per-step drop-off, and time-to-convert
  with the highest-value path and the biggest inter-touchpoint leak.
---

# customer-journey

Real City Holdings shoppers don't live in one channel — they discover on the app, compare on the web, and pick up in a City Mart store, or start in-store and reorder online. This skill reconstructs those cross-touchpoint paths from a unified customer id, shows which sequences actually lead to purchase, and finds where people fall out BETWEEN channels. It reframes single-channel funnels as one connected journey, so the team stops optimising a channel in isolation and starts fixing the hand-offs.

## The method
1. **Stitch identity.** Join events to ONE cross-channel customer id (loyalty/City Rewards id or hashed login). Without a stable id you can't follow a person across app→web→store — state the match rate and treat unmatched events as anonymous.
2. **Order the touchpoints.** For each customer, sort events by timestamp into a sequence of channels/stages (e.g. App-browse → Web-search → Add-to-cart → Store-pickup). Collapse repeats to readable paths.
3. **Path frequency & value.** Count customers per distinct path; attach conversion and MMK revenue per path. Rank paths by volume and by revenue — the common path and the valuable path may differ.
4. **Inter-touchpoint drop-off.** For each hand-off (channel N → N+1), drop-off = customers who didn't continue ÷ customers at N. Flag the transition that loses the most customers or the most MMK.
5. **Time-to-convert.** Median days from first touch to purchase, and touches-per-conversion. Long, many-touch journeys signal friction or considered purchases; short ones signal intent.

## Interpretation rules (guardrails)
- **Identity match is the foundation.** State the cross-channel id match rate; a low rate means paths are partial — caveat every conclusion. Never invent a link the id doesn't support.
- **Real numbers only; MMK; state period.** Report actual customer counts per path, not modelled ones; value paths in MMK for the stated window (MMT).
- **Attribute the sequence, not a single channel.** Don't credit the last touch alone; the journey's value is the whole path. If you must credit, say which model (first/last/linear).
- **Collapse noise.** Merge trivial repeats and micro-events into readable stages, or the "top paths" are all unique-once and useless.
- **Minimum sample.** ≥ ~200 customers on a path before quoting its conversion or drop-off.

## Output shape
- **Top paths table:** path (channel sequence) · customers · conversion % · MMK revenue · median days-to-convert.
- **Hand-off leaks:** channel-to-channel transition · customers lost · % · MMK at risk — biggest first.
- **Journey KPIs:** avg touches per conversion, median time-to-convert, cross-channel share (customers using ≥2 channels).
- **So-what:** the hand-off to fix (e.g. app-browse → web-checkout) and the high-value path to promote. Hand off to `dashboard-pro` for a path/Sankey view or `pdf-report`.

## Worked example
> **City Holdings, City Rewards members, last quarter.** Cross-channel id matches 71% of events. Top path by volume: App-browse → App-cart → Store-pickup (BOPIS), 42,000 members, converts 61%, median 1.2 days. Top path by value: Web-research → App-purchase → home delivery, fewer members but 1.7× the basket. Biggest leak: App-browse → Web (add-to-cart) loses 58% of members who switch devices mid-journey — carts don't carry over.
> **Decision:** the money leak is a broken cross-device cart, not any single channel's funnel. Make the cart persist app↔web for logged-in members; that hand-off alone touches ~30,000 members/quarter. Promote BOPIS (the reliable high-conversion path) in the app, and protect the high-value web-research→app path with saved comparisons.

## Related
- `omnichannel` — cross-channel behaviour and BOPIS in depth.
- `ecommerce-funnel` — the single-channel funnel each touchpoint contains.
- `cohort-retention` — whether these journeys bring customers back.
