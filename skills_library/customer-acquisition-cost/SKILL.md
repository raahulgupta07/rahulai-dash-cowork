---
name: customer-acquisition-cost
when: on_intent
description: Customer Acquisition Cost (CAC) analysis for City Holdings retail — fully-loaded marketing/sales spend per NEW customer, split by channel, for loyalty enrolment and banner acquisition. Pick it for "CAC", "cost to acquire a customer", "acquisition cost by channel", "how much to sign up a loyalty member".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks for CAC, cost per new customer, or acquisition efficiency by
  channel for City Rewards loyalty or a City Holdings banner. Needs acquisition spend by
  channel/period and the count of NEW (first-ever-purchase or newly-enrolled) customers by the
  same channel/period. Produces a blended and per-channel CAC readout with a channel-mix call.
---

# customer-acquisition-cost

Growth that costs more to buy than the customer is worth is not growth — it's a subsidy. CAC is the price City Holdings pays to turn a stranger into a first-time City Mart shopper or a City Rewards member, and it only means something channel by channel: a blended CAC hides the cheap channels you should scale and the expensive ones you should cut. It is half of the unit-economics equation (the other half is LTV).

## The method
1. **Define "new" precisely.** A new customer = first-ever purchase (or first loyalty enrolment) in the period, not a returning or reactivated one. State the definition — reactivations are a different, cheaper motion.
2. **Load the cost fully.** acquisition_cost = media + promotion/sign-up incentive + creative/production + the acquisition share of sales/field cost. Exclude retention/CRM spend aimed at existing customers.
3. **Blended CAC.** **CAC = total acquisition spend ÷ number of new customers** in the period.
4. **Per-channel CAC.** Same formula within each channel, using that channel's spend and the new customers it sourced (last-touch or a stated attribution rule). Name the attribution method.
5. **Sanity vs value.** Pair CAC with early value signals — first-basket margin, 90-day repeat rate — so a low CAC that buys one-and-done customers is exposed. Full payback lives in `customer-lifetime-value` (LTV:CAC).
6. **Trend it.** CAC by month/channel — rising CAC at flat volume means the channel is saturating.

## Interpretation rules (guardrails)
- **New only.** Never divide acquisition spend by all buyers — that understates CAC massively; count first-ever customers.
- **Fully loaded, or say what's excluded.** A media-only CAC and a fully-loaded CAC differ 2-3×; state which and what's in it.
- **Attribution is a stated assumption.** Channel CAC depends on the attribution rule — declare last-touch/first-touch and treat it as an assumption, not a fact.
- **Real numbers only; MMK; state the period.** Don't fabricate channel splits when attribution data is missing — report blended and flag the gap.
- **Minimum sample.** Need ≥50 new customers in a channel-period before quoting its CAC; thin channels are indicative only.

## Output shape
- **Blended CAC:** total spend (MMK) · new customers · CAC (MMK).
- **Per-channel table:** channel · spend · new customers · CAC · 90-day repeat % · verdict.
- **Trend:** CAC by month/channel.
- **So-what:** scale the low-CAC/high-repeat channels, cut the high-CAC/one-and-done. Hand off to `customer-lifetime-value` for LTV:CAC, and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Rewards enrolment, one quarter, three channels.**
> In-store QR sign-up: spend MMK 9m, 6,400 new members → **CAC MMK ~1,410**, 90-day repeat 58%. Paid social: spend MMK 26m, 3,100 new → **CAC MMK ~8,390**, repeat 34%. Referral: spend MMK 5m, 2,900 new → **CAC MMK ~1,720**, repeat 61%.
> **Decision:** in-store and referral acquire loyal members cheaply (~MMK 1,400-1,700, high repeat); paid social costs 5-6× more and buys weaker members — cap it and push the enrolment target onto in-store QR and referral incentives; confirm the call against LTV:CAC before fully cutting social.

## Related
- `customer-lifetime-value` — the value side; CAC only judged against LTV (LTV:CAC).
- `marketing-roi` — MROI on acquisition margin vs spend.
- `loyalty-program` — enrolment and downstream value of acquired members.
