---
name: lead-scoring
when: on_intent
description: Score sales/CRM leads and accounts on fit × engagement to rank conversion propensity, so City Holdings' trade-sales and distribution teams (Pahtama, Premium) spend time on the leads most likely to buy instead of working the list top-to-bottom.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "score our leads", "which leads should reps call first", "lead / account
  prioritization", "hot vs cold leads", "propensity to convert", "why is this lead high/low". Needs: leads
  with fit attributes (segment, size, region, channel), engagement signals (visits, calls, quotes, orders,
  recency), and historical won/lost outcomes to calibrate. Produces: a 0–100 propensity score per lead, an
  A/B/C priority tier, the top-N call list, and the drivers behind each score.
---

# lead-scoring

Reps have limited hours; the lead list is long. City Holdings' trade-sales and distribution teams win when they call the right outlets and accounts first. This skill ranks leads by conversion propensity using two axes — **fit** (does this account look like the ones we win?) and **engagement** (are they showing buying signals?) — so the team works A-leads before C-leads and stops burning field time on accounts that will never convert.

## The method
1. **Fit score (0–100).** Weighted match of the lead's attributes to the profile of historically won accounts — segment, outlet size/tier, region, channel, product need. Calibrate weights from `win-rate` by segment, don't guess.
2. **Engagement score (0–100).** Recency-weighted signals: field visits, calls, quotes requested, samples taken, sample orders, portal activity; decay old activity so a lead cold for months doesn't score high.
3. **Combine.** `propensity = fit × engagement` (normalized), or a weighted blend; a hot signal on a poor-fit account still shouldn't top a good-fit engaged one — state the blend.
4. **Tier.** Cut A/B/C by score bands (or by expected value = propensity × typical deal MMK). A = call now, B = nurture, C = deprioritize.
5. **Explain & act.** For each top lead, name the 1–2 drivers (fit + the live signal) so the rep opens with the right pitch; route the list to the field.

## Interpretation rules (guardrails)
- Real signals only; state the **period** and recency window; never fabricate an engagement event or a fit attribute — missing data lowers confidence, it isn't a zero.
- **Calibrate on real outcomes** — a score not tied to actual won/lost history is astrology; show that A-leads actually convert better than C.
- Fit without engagement = a target you're not talking to; engagement without fit = a tyre-kicker. Both must be present to score A.
- Decay old activity — a lead that engaged six months ago and went quiet is not hot.
- Exclude duplicate/merged leads and already-customers (unless the intent is cross-sell → `cross-sell-upsell`).
- Don't over-weight vanity signals (a portal login ≠ a quote request); weight by proven predictive power.

## Output shape
- **Headline:** count of A-leads and their combined expected value (MMK); the single strongest lead.
- **Table:** top-N leads — fit, engagement, propensity 0–100, tier, expected value (MMK), top driver.
- **Chart:** fit×engagement scatter (quadrants) with tier colouring (hand to `visualization-builder`).
- **So-what:** the call list and the opening angle per lead; feeds the funnel top → `sales-pipeline`, existing-customer whitespace → `cross-sell-upsell`, coverage context → `territory-analysis`, list export → `excel-workbook`.

## Worked example
> **User:** "Which of our 240 new trade leads should the Yangon reps call first?"
>
> 31 A-leads, combined expected value **MMK 210M**. Top lead — a mid-tier grocery chain: fit **88** (matches our best-converting modern-trade profile) × engagement **74** (requested a Pahtama price list + took samples last week). 96 C-leads (poor fit or cold ≥90 days) deprioritized.
>
> **So what:** point the 4 Yangon reps at the 31 A-leads this week, opening on the sampled SKUs; park the 96 C-leads in a nurture drip, don't spend field visits on them. Feed the A-leads into `sales-pipeline` as new Qualified deals.

## Related
- `win-rate` (skill) — supplies the segment conversion history that calibrates fit weights.
- `sales-pipeline` (skill) — where scored A-leads enter as qualified deals.
- `rfm-segmentation` (skill) — the engagement/recency scoring pattern for existing customers.
