---
name: email-campaign
when: on_intent
description: Email marketing campaign analysis for City Holdings retail — open, click, conversion and deliverability for City Rewards loyalty and banner email/SMS sends. Pick it for "email performance", "open rate", "click-through rate", "email conversion", "deliverability", "unsubscribe rate", "bounce rate".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how a City Holdings email/SMS campaign performed — opens,
  clicks, conversions, or deliverability/list health. Needs send-level data (sent, delivered,
  opens, clicks, unsubscribes, bounces, complaints) joined to conversions/orders. Produces an
  email-funnel + deliverability readout with a content/list/send-time call.
---

# email-campaign

Owned email and SMS to the City Rewards base is the cheapest, highest-ROI channel City Holdings has — but only if messages land, get opened, and drive a basket rather than an unsubscribe. This skill reads the full funnel from delivered to converted plus the list-health signals (bounces, complaints, unsubscribes) that quietly decay the channel if ignored.

## The method
1. **Deliverability first.** delivery rate = delivered ÷ sent; bounce rate = bounces ÷ sent (split hard vs soft); complaint rate = spam complaints ÷ delivered. A campaign that didn't land can't be judged on opens.
2. **Open.** open rate = unique opens ÷ delivered (delivered, not sent). Note open rates are inflated/unreliable post-privacy-changes — treat as directional, lead on clicks.
3. **Click.** CTR = unique clicks ÷ delivered; CTOR (click-to-open) = clicks ÷ opens — CTOR isolates whether the CONTENT worked once opened.
4. **Convert.** conversion rate = orders ÷ delivered (or ÷ clicks); revenue and margin per email = incremental margin ÷ emails delivered — the number that justifies the send.
5. **List health.** unsubscribe rate = unsubs ÷ delivered; net list growth. Rising unsubs/complaints = over-mailing or poor targeting.
6. **Cut and test.** By segment (RFM tier, banner), subject line, send time, and A/B variant (tie to `ab-test-analysis`). Compare against a hold-out to get INCREMENTAL revenue, not just attributed.

## Interpretation rules (guardrails)
- **Deliverability gates everything.** Always report delivery/bounce/complaint first; low delivery invalidates open/click reads.
- **Lead on clicks and conversion, not opens.** Open tracking is unreliable — use it directionally; judge campaigns on CTR, CTOR and conversion.
- **Incremental revenue needs a holdout.** Attributed email revenue over-credits (buyers who'd have come anyway); quote incremental where a control exists, else label attributed.
- **Real numbers only; MMK; state the period and denominators** (÷delivered vs ÷sent vs ÷opens). Exclude non-human opens.
- **Minimum sample.** Need ≥1,000 delivered (or a real A/B split) before quoting rates as reliable; smaller sends indicative only.

## Output shape
- **Deliverability:** sent · delivered · delivery % · bounce % (hard/soft) · complaint %.
- **Engagement funnel:** open % · CTR · CTOR · conversion % · unsubscribe %.
- **Value:** orders · incremental margin (MMK) · **margin per email**.
- **Segment/variant table:** segment or subject/send-time · CTR · conversion · verdict.
- **So-what:** subject/content/send-time/segment actions and any list-health warning. Hand off to `ab-test-analysis` for the test read and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Rewards "Weekend Fresh" email, 620,000 delivered, one send.**
> Delivery 97.4%, hard bounce 0.6%, complaint 0.04% (healthy). Open 34% (directional), CTR 3.8%, CTOR 11%, conversion 1.9% → 11,780 orders, incremental margin (vs 5% holdout) MMK 41m → **margin per email ≈ MMK 66**. Unsubscribe 0.22%. Segment split: "lapsed" tier converted 0.4% but unsubscribed 0.9%.
> **Decision:** strong economics on the active base (MMK 66/email is excellent) — keep the format; but the lapsed tier is being over-mailed (low conversion, 4× the unsubscribe rate) — pull them into a lighter reactivation stream rather than the weekly blast, protecting long-term deliverability and list size.

## Related
- `ab-test-analysis` — subject-line / send-time A/B significance.
- `loyalty-program` — the City Rewards base being mailed and downstream redemption.
- `content-performance` — email creative as a content asset.
