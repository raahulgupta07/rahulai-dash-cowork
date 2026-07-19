---
name: seo-sem
when: on_intent
description: SEO and SEM performance analysis for City Holdings retail — organic traffic and keyword rank (SEO) plus paid-search clicks, CPC, CTR and ROAS (SEM) for City Mart / City Care / Seasons digital properties. Pick it for "SEO performance", "keyword rankings", "paid search ROAS", "CPC", "Google Ads performance", "organic traffic".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks about search performance — organic traffic/rankings (SEO) or
  paid-search spend/CPC/ROAS (SEM) — for a City Holdings web property or e-commerce. Needs
  keyword/landing-page data (impressions, clicks, position, traffic) for SEO and spend, clicks,
  conversions, revenue for SEM. Produces a combined search readout with a keyword/budget call.
---

# seo-sem

Search is where retail demand declares itself — someone typing "supermarket delivery Yangon" or "pharmacy near me" is a customer with intent. This skill measures both halves: SEO (earning that traffic free through rank) and SEM (buying it through paid search), and keeps them honest — you don't pay for clicks on terms you already rank #1 for organically, and you don't ignore high-intent terms where you're invisible.

## The method
1. **SEO — visibility.** Per keyword/page: impressions, average position (rank), organic clicks, and CTR = clicks ÷ impressions. Track rank movement and the share of clicks going to page-1 positions.
2. **SEO — traffic & value.** Organic sessions, and where trackable, organic conversions × avg order margin. Segment by branded vs non-branded terms (branded traffic isn't "won" by SEO).
3. **SEM — efficiency.** CPC = spend ÷ clicks; CTR = clicks ÷ impressions; conversion rate = conversions ÷ clicks; CPA = spend ÷ conversions.
4. **SEM — return.** **ROAS = revenue ÷ ad spend** (report margin-ROAS = margin ÷ spend too — revenue-ROAS hides thin margins). Impression share shows demand you're leaving on the table.
5. **Combine.** Overlay paid and organic per keyword: cut/reduce paid bids where organic rank is already strong; add paid where organic is weak but intent (and conversion) is high.
6. **Trend & diagnose.** Rank, CPC and ROAS over time; a rising CPC at flat conversion = auction heating or quality-score slipping.

## Interpretation rules (guardrails)
- **ROAS on margin, not just revenue.** A 5× revenue-ROAS on a 10% margin category barely breaks even; report margin-ROAS.
- **Don't pay for what you own.** Flag paid spend on terms with strong organic rank — often incremental-zero cannibalisation; test with a holdout before claiming the paid conversions.
- **Branded vs non-branded.** Separate them everywhere — branded search is cheap and converts high but reflects existing demand, not new reach.
- **Real numbers only; MMK; state the period.** Don't fabricate rank or conversions when tracking is partial; mark untracked.
- **Minimum sample.** Need ≥100 clicks (SEM) or stable impressions (SEO) before quoting a keyword's CTR/ROAS/rank trend; thin terms are indicative only.

## Output shape
- **SEO KPIs:** organic sessions · avg position · CTR · page-1 share · top gaining/losing keywords, branded vs non-branded.
- **SEM KPIs:** spend (MMK) · clicks · CPC · CTR · conversion % · CPA · **ROAS ×** (revenue & margin) · impression share.
- **Combined keyword table:** keyword · organic rank · paid spend · paid ROAS · recommendation (bid up / down / drop / add).
- **So-what:** the keyword and budget moves. Hand off to `marketing-roi` for blended payback and `dashboard-pro` / `excel-workbook` for the report.

## Worked example
> **City Mart e-commerce, one month.**
> SEM: spend MMK 14m, 47k clicks, CPC MMK ~300, conversion 2.8%, **ROAS 3.1× revenue / 0.9× margin**. "city mart delivery" (branded) ate 40% of spend at ROAS 8× — but organic rank #1 already. SEO: organic sessions +12% MoM, non-branded "grocery delivery yangon" moved rank 9→5.
> **Decision:** the branded paid spend is largely buying clicks organic already earns — cut branded bids and run a holdout to confirm minimal incremental loss, redeploying budget to non-branded high-intent terms where organic is climbing but not yet page-1; watch the sub-1× margin-ROAS overall — the account looks positive only on revenue, so tighten toward margin-positive terms.

## Related
- `marketing-roi` — fold search return into blended MROI.
- `content-performance` — landing-page/content conversion behind the clicks.
- `media-mix-model` — search as channels within the overall mix.
