---
name: conversion-rate-optimization
when: on_intent
description: Conversion-rate optimization for City Holdings' digital channels — conversion by segment, device, and channel plus A/B-test uplift measurement. Pick it for "conversion rate", "CRO", "conversion by segment", "did the test lift conversion", "which device converts", "improve online conversion".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about online conversion rate, CRO, conversion split by
  segment/device/channel/new-vs-returning, or the measured uplift of an A/B test or a site
  change. Needs sessions/users with a purchase flag (and a variant/test id for uplift work),
  for City Mart online, the app, or the marketplace. Produces conversion by segment and a
  test-uplift read with statistical caution.
---

# conversion-rate-optimization

Conversion rate is the single lever that turns existing traffic into more orders without buying a single extra visitor. This skill does two jobs for City Mart's digital channels: (1) find WHERE conversion is weak — which segment, device, or channel underperforms — and (2) measure whether a change (new checkout, promo banner, faster page) actually LIFTED conversion, versus normal noise. It keeps the team from celebrating a random good week as a "win".

## The method
1. **Base conversion** = purchasing sessions ÷ total sessions (or converting users ÷ users). Pick one entity and state it. Dedupe sessions.
2. **Segment it.** Compute conversion by device (mobile/desktop/app), by channel (organic/paid/email/…), by new vs returning, and by member vs guest. The gap between segments is where the opportunity lives.
3. **Find the drag.** Rank segments by (volume × conversion gap vs the site average) — a big segment converting slightly below average beats a tiny segment converting terribly.
4. **A/B uplift** = conversion(variant) − conversion(control), with variants assigned randomly and measured over the same period. Report absolute and relative uplift and whether it's significant (don't call a 0.3pt wobble on small n a win).
5. **Value it.** Extra orders = uplift × eligible sessions; value in MMK at the segment's average order value. Confirm no novelty effect by watching the uplift hold beyond the first days.

## Interpretation rules (guardrails)
- **Real numbers only; state period & entity; dedupe.** A conversion rate without its denominator definition and window is unusable — always state both (MMT).
- **Segment before you optimise.** A blended site conversion hides the fix; never recommend a change off the aggregate alone.
- **A test needs a control and enough sample.** No random control = no causal claim; call it a correlation. Don't stop a test the moment it looks good (peeking inflates false wins) — pre-commit a sample/duration.
- **Significance, not vibes.** Quote the uplift with a confidence read; a small n or a short window can't support a decision. Mind Simpson's paradox — a variant can win overall yet lose in every device.
- **Currency is MMK.** Size every uplift in MMK per period, not just in percentage points.

## Output shape
- **Conversion matrix:** segment/device/channel · sessions · conversion % · vs-site gap · MMK opportunity.
- **Test result:** control vs variant conversion, absolute + relative uplift, significant y/n, MMK/period.
- **Priority list:** the 2–3 highest-MMK segments or tests to act on.
- **So-what:** the change to ship or the segment to target. Hand off to `dashboard-pro`, `ab-test-analysis` for rigorous test stats, or `pdf-report`.

## Worked example
> **City Mart online, guest-checkout A/B, 3 weeks.** Control (forced login) converts **4.1%**; variant (guest checkout) **4.9%** on 60,000 sessions/arm → **+0.8pt / +20% relative**, holding through week 3, significant. Separately, mobile converts 3.6% vs desktop 6.2% site-wide — the biggest volume-weighted drag.
> **Decision:** ship guest checkout — at ~1.2m eligible sessions/month that's ~9,600 extra orders ≈ MMK 340m/month. Then aim the next test at mobile checkout (the largest gap), not desktop. Do NOT roll the win into a "mobile is fine" story — mobile is where the remaining money is.

## Related
- `ab-test-analysis` — the rigorous test-statistics engine for uplift claims.
- `ecommerce-funnel` — locate the step where conversion leaks.
- `cart-abandonment` — the checkout-stage conversion problem in MMK.
