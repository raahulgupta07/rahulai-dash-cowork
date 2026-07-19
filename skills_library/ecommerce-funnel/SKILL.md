---
name: ecommerce-funnel
when: on_intent
description: The e-commerce purchase funnel for City Holdings' online store and app — product view → add-to-cart → checkout → purchase, with step-by-step conversion and drop-off. Pick it for "ecommerce funnel", "view to cart", "checkout drop-off", "where do we lose online shoppers", "add-to-cart rate", "purchase rate".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about the online shopping funnel, add-to-cart rate, checkout
  drop-off, view→purchase conversion, or "where buyers fall out". Needs an events table (session
  or user id, event type in view/add_to_cart/checkout/purchase, timestamp) for City Mart online
  or the app. Produces per-step counts, step-to-step conversion, overall conversion, and the
  users lost at each transition, with the biggest leak flagged.
---

# ecommerce-funnel

Every online order passes through the same gates: see a product, add it to the cart, start checkout, pay. This skill measures how many shoppers clear each gate and where the biggest fall-out is, so City Mart online and the app team fix the one step that costs the most orders — not the step that merely feels broken. It is the diagnostic behind "traffic is fine but sales are flat": the leak is somewhere between view and purchase.

## The method
1. **Fix the step order.** The canonical funnel is Product View → Add-to-Cart → Checkout Started → Purchase. Confirm the real event names in the data before counting.
2. **Count distinct users (or sessions) per step.** A user who added 3 items counts once at Add-to-Cart. Use the SAME entity (user or session) across all steps — mixing them breaks the ratios.
3. **Step conversion** = users at step N ÷ users at step N−1. Add-to-cart rate = carts ÷ views; checkout rate = checkouts ÷ carts; purchase rate = purchases ÷ checkouts.
4. **Overall conversion** = purchases ÷ product views (or ÷ sessions), the top-to-bottom rate.
5. **Drop-off** = users lost at each transition (N−1 minus N) and its %. Rank the transitions by users lost to find the single most expensive leak; segment by device and by new vs returning where it matters.

## Interpretation rules (guardrails)
- **Same entity, same window; dedupe.** One user per step; state the period (MMT). Never count purchase events > checkout events by mixing sessions and users.
- **Order is monotonic.** Later-step counts can't exceed earlier steps — if they do, the event mapping or de-dup is wrong; fix it before reporting.
- **Biggest %-drop ≠ biggest loss.** A 40% drop on a small step can cost fewer orders than a 15% drop on a huge step. Rank by absolute users lost, then quote the %.
- **Real numbers only; MMK for value.** Don't fabricate steps the data lacks (e.g. no "payment" event → don't invent it). Value the recovered orders in MMK at the current average order value.
- **Minimum sample.** ≥ ~500 users entering a step before quoting its conversion; segment cells need volume too.

## Output shape
- **Funnel table:** step · users · step-conversion % · overall % · users lost.
- **Biggest-leak call:** the one transition losing the most orders, with the MMK value of a realistic recovery.
- **Segment cut:** the funnel for mobile vs desktop vs app, or new vs returning, if a segment leaks worse.
- **So-what:** the fix for that step. Hand off to `dashboard-pro` for a funnel widget, or `cart-abandonment` when the leak is at cart/checkout.

## Worked example
> **City Mart app, last 14 days.** Views 900,000 → Carts 171,000 (**19% add-to-cart**) → Checkouts 68,400 (**40% cart→checkout**) → Purchases 47,900 (**70% checkout→purchase**). Overall **5.3%**. The largest absolute loss is cart→checkout: 102,600 shoppers with items never start checkout.
> **Decision:** the leak isn't payment (70% clears) — it's the cart-to-checkout step; delivery-fee surprise and forced login are the usual causes. Show the delivery fee earlier and enable guest checkout. Recovering even 5 points there (40%→45%) is ~8,500 more orders per 14 days ≈ MMK 300m at the current AOV.

## Related
- `cart-abandonment` — deep-dive the cart/checkout leak and recovery.
- `conversion-rate-optimization` — lift each step's rate by segment and test.
- `web-analytics` — the traffic that feeds the top of this funnel.
