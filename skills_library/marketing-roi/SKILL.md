---
name: marketing-roi
when: on_intent
description: Marketing ROI (MROI) analysis for City Holdings retail — incremental gross margin generated per MMK of marketing spend, by campaign / channel / banner, using the counterfactual not gross revenue. Pick it for "marketing ROI", "was the spend worth it", "return on marketing", "which channel pays back".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks for marketing ROI / MROI, payback on marketing spend, or which
  campaign/channel returns the most. Needs marketing spend by campaign/channel, incremental
  sales (from a baseline or holdout), and unit/category gross margin. Produces an MROI readout
  per campaign/channel with a keep/scale/cut call.
---

# marketing-roi

Revenue attributed to marketing is easy to inflate and easy to fool yourself with — the only honest question is how much *extra gross margin* each MMK of spend created versus what would have happened with no marketing at all. For City Holdings, where marketing runs across City Mart, Ocean, City Care, Seasons and the loyalty programme, a single blended "ROI" hides channels that pay back 3× and channels that quietly lose money.

## The method
1. **Incremental revenue, not gross.** incremental_revenue = actual − baseline (or actual − baseline × holdout_ratio when a holdout exists). Never attribute total post-campaign sales to the campaign.
2. **Convert to margin.** incremental_margin = incremental_revenue × gross_margin_% (use the category/SKU margin AT the promoted price, not list margin).
3. **Total the true cost.** marketing_cost = media/production spend + discount funding + fixed campaign cost. Discount depth given away is a cost, not free.
4. **MROI.** **MROI = incremental_margin ÷ marketing_cost.** Report as a ratio (×) and as % return = (incremental_margin − marketing_cost) ÷ marketing_cost.
5. **Payback & decay.** payback period = time for cumulative incremental_margin to cover cost; include the post-period so pull-forward dips don't overstate return.
6. **Compare like-for-like.** Rank campaigns/channels by MROI on the SAME margin and counterfactual basis; flag any built on gross or attributed (non-incremental) numbers as not comparable.

## Interpretation rules (guardrails)
- **Margin, never revenue.** A campaign can 5× revenue and lose money if it's all deep discount — MROI is on margin net of the discount given away.
- **Counterfactual is mandatory.** No baseline/holdout = no MROI, only a spend report. Say so rather than quoting a fake number.
- **Real numbers only; MMK; state the period and the margin basis** (promo-price margin vs list). Exclude returns.
- **Don't blend away the losers.** Report per-channel/per-campaign MROI, not one org-wide figure that hides negative channels.
- **Minimum sample.** Need a credible incremental estimate (holdout or ≥30 store-days) before quoting MROI; below that, indicative only.

## Output shape
- **MROI KPIs per campaign/channel:** spend (MMK) · incremental revenue · incremental margin · **MROI ×** · % return · payback.
- **Ranked table:** channel/campaign · MROI · incremental margin · verdict, sorted best→worst.
- **So-what:** scale the >1.5× payers, fix or cut the <1×; state which numbers are incremental vs attributed. Hand off to `dashboard-pro` / `excel-workbook` / `pdf-report`.

## Worked example
> **City Mart Q2 marketing, three channels.**
> Loyalty SMS: spend MMK 18m, incremental margin MMK 61m → **MROI 3.4×**. In-store radio+POS: spend MMK 30m, incremental margin MMK 42m → **1.4×**. Paid social: spend MMK 22m, incremental margin MMK 15m → **0.68× (loses money)**.
> **Decision:** shift budget from paid social into loyalty SMS (highest payback with headroom to scale), keep in-store as a modest positive, and pause paid social until the creative/targeting is fixed — its <1× means every kyat spent destroys margin.

## Related
- `campaign-performance` — supplies the incremental uplift MROI divides by spend.
- `media-mix-model` — reallocate budget across channels once each channel's return is known.
- `customer-acquisition-cost` — MROI on acquisition specifically (cost per new customer vs their margin).
