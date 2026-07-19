---
name: retention-analysis
when: on_intent
description: Measures customer retention and churn by cohort — how many customers come back after their first purchase or service interaction — for City Holdings across City Mart membership, City Care pharmacy, and online, so loyalty is grown deliberately not hoped for.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about retention, churn, repeat customers, cohort retention,
  "how many customers come back", drop-off after first purchase, or lapsed customers. Needs
  a table of customer activity over time (customer id, activity/order date, optional segment);
  produces cohort retention curves, the churn rate, and where drop-off concentrates.
---

# retention-analysis

Winning a City Holdings customer costs far more than keeping one — a retained City Mart member or City Care patient buys again at almost no acquisition cost, and a lapsed one is a silent loss the P&L feels months later. Retention is the truest measure of whether the customer experience actually earns loyalty. This skill measures how many customers come back, cohorted so trends aren't hidden, and shows where the drop-off happens so retention is a lever, not luck.

## The method

1. **Scope and define activity.** State the period and what "active" means (a purchase, a visit, an app session). Define the cohort key — usually the customer's first-activity month.
2. **Build cohorts** — group customers by their first-activity period; for each cohort track how many are still active in each later period.
3. **Retention** = customers from a cohort active in period N ÷ customers in the cohort's base × 100. Plot the retention curve per cohort (the classic triangle).
4. **Churn** = 1 − retention for the period, i.e. lapsed ÷ base × 100. Fix the lapse window (e.g. no activity in 90 days = churned) and state it.
5. **Segment** — split retention by channel, membership tier, product category, or acquisition source; rank segments by retained-value, not just count.
6. **Trend** — compare recent cohorts to older ones; is the business retaining new customers better or worse over time?

## Interpretation rules (guardrails)

- **Real numbers only.** Compute from the actual activity log; never invent a retention curve. State the period, the cohort base sizes, and the lapse window.
- **Define the churn window explicitly.** "Churned" means nothing without a no-activity window — a 30-day and a 180-day definition give very different rates; state it every time.
- **Young cohorts are incomplete.** A cohort from last month has no 6-month retention yet — never compare a full cohort's month-6 to a young cohort's unavailable data; mark incomplete cells.
- **Minimum sample.** Don't report retention for a cohort/segment below ~30 customers — label it indicative.
- **Retention is not the same as growth.** New-customer inflow can mask rising churn; report both.
- **PII care.** Cohort and segment aggregates only; never expose an individual customer's history.

## Output shape

- **Headline:** overall retention at a key horizon (e.g. month-3), churn rate, lapse window, and trend across cohorts.
- **Cohort triangle:** retention % by cohort × period (heatmap), incomplete cells marked.
- **Segment table:** retention by channel/tier ranked worst-first with base sizes.
- **So-what:** the earliest period where drop-off is steepest — the moment to intervene.
- Hand off to `csat-nps` (does low NPS predict this churn?), `voice-of-customer` (why they leave), `dashboard-pro` / `pdf-report` for the review.

## Worked example

> **City Mart members, 2025 monthly cohorts, 90-day lapse window.**
>
> **Month-3 retention 46%, churn steepest between month 1 and month 2 (retention 78%→54%).**
> - Recent cohorts (Q2) retain 4 pts worse than Q1 cohorts at month-2; drop-off concentrates in members acquired via one-off promo discounts.
> - **So what:** the leak is right after the first repeat, and promo-acquired members leak fastest — target a month-2 re-engagement offer at that cohort rather than buying more promo signups.

## Related

- `csat-nps` (skill) — does a low satisfaction segment actually churn here?
- `voice-of-customer` (skill) — the reasons lapsed customers give.
- `customer-feedback` (skill) — survey signal that precedes churn.
