---
name: social-media-analytics
when: on_intent
description: Social-media performance analysis for City Holdings retail — engagement, reach, follower growth and sentiment across the City Mart / City Care / Seasons social channels. Pick it for "social media performance", "engagement rate", "reach on Facebook", "sentiment", "which posts worked".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how City Holdings' social channels are performing — engagement,
  reach, follower growth, or sentiment — or which content/posts worked. Needs post-level data
  (channel, date, type, impressions, reach, engagements) and, for sentiment, comment/mention
  text or scored sentiment. Produces an engagement/reach/sentiment readout with a content call.
---

# social-media-analytics

Follower counts are a vanity number; what moves the retail business is whether posts reach real people, make them engage, and leave them feeling positive about the banner. For City Holdings' Facebook-led social presence across City Mart, City Care and Seasons, this skill separates the content that earns reach and warmth from the noise, so the social budget backs formats that actually build the brand.

## The method
1. **Reach vs impressions.** reach = unique accounts served; impressions = total views. Report both; frequency = impressions ÷ reach. Organic vs paid reach split matters — separate them.
2. **Engagement rate.** engagement_rate = total engagements (reactions + comments + shares + saves + clicks) ÷ reach (preferred) or ÷ impressions or ÷ followers — STATE the denominator, they differ hugely. Weight by action: a share > a comment > a reaction.
3. **Follower growth.** net follower growth = gained − lost per period, and growth rate %; a spike with high unfollows next week = wrong-audience reach.
4. **Sentiment.** % positive / neutral / negative of comments/mentions (from scored text), and net sentiment = %positive − %negative. Trend it over time and around campaigns.
5. **Content breakdown.** Engagement rate and reach by post type (video/image/carousel/reel), theme and posting time — find the formats and slots that earn reach.
6. **Trend & anomalies.** Track the metrics over time; flag negative-sentiment spikes (service issues, stockouts) for the team.

## Interpretation rules (guardrails)
- **Reach over followers.** A 300k-follower page reaching 8k per post has a distribution problem — lead with reach and engagement rate, not follower count.
- **State the engagement denominator.** ÷reach, ÷impressions and ÷followers give wildly different rates; pick one, name it, keep it consistent.
- **Sentiment is a signal, not a verdict.** Sample and spot-check auto-scored sentiment; sarcasm/Burmese-English mix mis-scores — flag confidence.
- **Real numbers only; state the period, channel and organic/paid split.** Don't fabricate reach when only impressions are logged.
- **Minimum sample.** Need enough posts (≥15-20) before ranking a content type, and enough comments (≥50) before quoting sentiment for a period.

## Output shape
- **Reach/engagement KPIs:** reach · impressions · frequency · engagement rate (denominator named) · organic vs paid.
- **Growth line:** net follower growth · growth rate %.
- **Sentiment:** % pos/neu/neg · net sentiment · trend, with flagged negative spikes.
- **Content table:** post type/theme/time · reach · engagement rate · verdict (do more / stop).
- **So-what:** the formats/slots to double down on and any service issue surfaced by sentiment. Hand off to `content-performance` for downstream conversion and `dashboard-pro` / `pdf-report` for the report.

## Worked example
> **City Mart Facebook, one month, 24 posts.**
> Reach averaged 46k/post (organic 31k, paid 15k), engagement rate 4.1% of reach. Reels 6.8% vs static images 2.3% vs link posts 1.1%. Net follower growth +3,200 (+1.4%). Net sentiment +38%, but a −negative spike on week 3 traced to comments about an out-of-stock promo item.
> **Decision:** shift the content plan toward reels (3× the engagement of static, and they earn the most organic reach) and cut low-engagement link posts; feed the week-3 stockout complaints to ops — the sentiment dip was a supply problem showing up on social, not a content problem.

## Related
- `content-performance` — whether social content converted to sales, not just engagement.
- `campaign-performance` — social as one channel inside a paid campaign.
- `brand-health` — connect sentiment trend to tracked brand perception.
