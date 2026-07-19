---
name: cart-abandonment
when: on_intent
description: Cart & checkout abandonment for City Holdings' online store and app — abandonment rate, recoverable revenue lost, and recovery-flow effectiveness. Pick it for "cart abandonment", "abandoned carts", "why don't carts convert", "lost online revenue", "checkout drop-off value", "recovery emails".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about abandoned carts/checkouts, abandonment rate, lost online
  revenue, or the impact of recovery flows (email/push/SMS). Needs cart events (cart id/user id,
  created timestamp, items + value in MMK) and purchase events, plus recovery-message logs if
  available. Produces abandonment rate, MMK revenue left in carts, and recovery-flow conversion
  with a prioritised fix.
---

# cart-abandonment

A full cart that never gets paid is the most fixable loss in e-commerce — the shopper already chose the products and stated intent. For City Mart online and the app, this skill quantifies how many carts are abandoned, how much MMK that represents, and how well the recovery flows win it back. Unlike a raw funnel drop-off, it puts a currency value on the leak so the team can size the prize before investing in fixes.

## The method
1. **Define a cart.** A cart is created when the first item is added; it's abandoned if no purchase follows within the attribution window (state it — e.g. 24h). Dedupe by cart id (or user id + session).
2. **Abandonment rate** = abandoned carts ÷ carts created. The complement is cart-recovery/conversion rate = purchased carts ÷ carts created.
3. **Lost revenue** = Σ MMK value of abandoned carts (use cart line-value, not list price; strip already-discounted amounts). Distinguish gross cart value from *recoverable* value (exclude out-of-stock or price-error carts).
4. **Recovery-flow effectiveness** = purchases attributed to a recovery message ÷ recovery messages sent, and recovered MMK ÷ abandoned MMK. Compare abandonment cause buckets: delivery fee, forced login, payment failure, stock-out at checkout, slow app.
5. **Prioritise.** Rank abandonment reasons by recoverable MMK, not by frequency — a rare stock-out on high-value baskets can beat many low-value delivery-fee bounces.

## Interpretation rules (guardrails)
- **Real numbers only; MMK; state the window.** Abandonment is meaningless without its time window — quote it. Don't count a cart abandoned if the purchase landed just outside a too-short window.
- **Recoverable ≠ total.** Never claim the whole abandoned-cart MMK as "lost revenue you can win back"; deduct duplicate carts, test carts, out-of-stock, and price-error carts. State the recoverable subset.
- **Attribute recovery honestly.** Credit a recovery message only when the purchase followed it within the window; don't claim organic returns as recovered. Hold out a control group to prove uplift.
- **Dedupe.** One cart per shopper-intent; a shopper who rebuilds a cart next day is a new cart, not a recovery of the old one unless linked.
- **Minimum sample.** ≥ ~200 carts in a reason bucket before quoting its rate.

## Output shape
- **KPIs:** carts created, abandonment %, abandoned MMK, recoverable MMK, recovered MMK, recovery %.
- **Reason table:** abandonment cause · carts · abandoned MMK · recoverable MMK — ranked by recoverable value.
- **Recovery read:** message channel · sent · recovered orders · recovered MMK · uplift vs control.
- **So-what:** the highest-MMK fix and the recovery flow to scale. Hand off to `dashboard-pro` or `pdf-report`; use `ecommerce-funnel` for the full-funnel context.

## Worked example
> **City Mart online, last 30 days.** 171,000 carts created, 123,100 abandoned → **72% abandonment**, MMK 4.9bn gross in abandoned carts; recoverable MMK ~2.1bn after stripping duplicates/out-of-stock. The recovery email wins **9%** of abandoners (vs 3% control ⇒ +6pt uplift), recovering ~MMK 190m. Top reason by value: delivery-fee shown only at checkout.
> **Decision:** 72% is high even for grocery, and the value sits in the delivery-fee surprise. Show the fee (and the free-delivery threshold) on the cart page, and add a push-notification arm to the recovery flow. Lifting recovery from 9%→13% on the recoverable base is ~MMK 85m/month, before any fee-transparency gain.

## Related
- `ecommerce-funnel` — the view→cart→checkout→purchase funnel this leak sits inside.
- `conversion-rate-optimization` — test the cart-page and checkout changes.
- `digital-campaign` — measure recovery-message ROAS.
