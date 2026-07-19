---
name: digital-campaign
when: on_intent
description: Digital marketing performance for City Holdings — spend → traffic → conversion → ROAS by campaign and channel across City Mart online, app, and marketplace. Pick it for "campaign performance", "ROAS", "digital ad spend", "cost per acquisition", "which campaign worked", "marketing efficiency", "CAC".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about digital campaign/ad performance, ROAS, CPA/CAC, cost per
  click, spend efficiency, or "which campaign or channel paid off". Needs campaign spend by
  channel/campaign plus the attributed traffic, orders, and revenue (MMK). Produces a
  spend→traffic→conversion→ROAS ladder by campaign with a scale/cut recommendation.
---

# digital-campaign

Digital marketing spend only earns its place if the orders it drives are worth more than it costs. This skill follows City Holdings' ad money down the chain — spend buys clicks, clicks become sessions, sessions convert to orders, orders make revenue — and computes the efficiency ratios (ROAS, CPA) that say which campaign to scale and which to kill. It stops "the campaign got a lot of clicks" from being mistaken for "the campaign made money".

## The method
1. **Assemble the ladder per campaign/channel.** Spend (MMK) → impressions → clicks → sessions → orders → revenue (MMK). Confirm the attribution model and window before joining orders to campaigns.
2. **Efficiency ratios.** CTR = clicks ÷ impressions; CPC = spend ÷ clicks; conversion = orders ÷ sessions; CPA/CAC = spend ÷ orders (or ÷ new customers).
3. **ROAS** = attributed revenue ÷ spend (MMK ÷ MMK). ROAS = 3.0 means MMK 3 back per MMK 1 spent; compare against the breakeven ROAS implied by gross margin, not against 1.0.
4. **Rank & size.** Rank campaigns by ROAS AND by absolute MMK profit contribution; a high-ROAS tiny campaign may matter less than a moderate-ROAS large one. Flag spend below breakeven ROAS.
5. **New vs repeat.** Split CAC for new customers from cost of re-engaging existing ones — acquiring and retaining have different economics and different fair ROAS targets.

## Interpretation rules (guardrails)
- **Real numbers only; MMK; state attribution & window.** Every ROAS depends on the attribution model (last-click / data-driven) and window — state them; the same campaign looks very different under different models.
- **ROAS vs the right breakeven.** Judge ROAS against margin-implied breakeven (1 ÷ gross-margin), not 1.0. A 2.0 ROAS can lose money at thin grocery margins.
- **Attribute correctly; don't double-count.** A conversion credited to two channels inflates both ROAS — reconcile to total actual orders/revenue. View-through and last-click can't be summed naively.
- **Clicks ≠ orders.** Never recommend on CTR/CPC alone; a cheap click that never converts is expensive per order.
- **Minimum spend/volume.** A ROAS off < ~50 attributed orders is noisy; aggregate small campaigns before ranking.

## Output shape
- **Campaign ladder:** campaign/channel · spend MMK · clicks · CPC · sessions · orders · conversion % · revenue MMK · CPA · ROAS.
- **Scale/cut list:** campaigns above vs below breakeven ROAS, with MMK to reallocate.
- **New-customer view:** CAC for new vs re-engagement, and payback context.
- **So-what:** where to shift budget. Hand off to `dashboard-pro`, `campaign-performance` for deeper creative/audience cuts, or `pdf-report`.

## Worked example
> **City Mart online, last month, breakeven ROAS ≈ 4.0 (25% gross margin).** Paid-search: spend MMK 120m, 6,000 orders, revenue MMK 660m → **ROAS 5.5**, CPA MMK 20,000. Paid-social prospecting: spend MMK 90m, 2,100 orders, revenue MMK 252m → **ROAS 2.8** (below breakeven). Retargeting: ROAS 9.1 but capped at MMK 30m spend.
> **Decision:** paid-search clears breakeven and scales — add budget. Paid-social prospecting loses money at 2.8 vs the 4.0 bar — cut or rework the creative/audience, don't defend it on click volume. Retargeting is efficient but volume-capped — it can't absorb the reallocated budget, so move the paid-social money into paid-search. Net: same spend, more profitable orders.

## Related
- `campaign-performance` — deeper creative/audience/placement breakdowns.
- `web-analytics` — the traffic quality behind the clicks.
- `conversion-rate-optimization` — lift the on-site conversion that ROAS depends on.
