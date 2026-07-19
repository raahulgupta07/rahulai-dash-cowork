---
name: app-usage
when: on_intent
description: Mobile app engagement for City Holdings' shopping and City Rewards app — DAU/MAU stickiness, retention curves, and feature adoption. Pick it for "app usage", "DAU", "MAU", "stickiness", "app retention", "feature adoption", "are people using the app", "active users".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about app active users, DAU/MAU/stickiness, retention (D1/D7/D30 or
  weekly cohorts), session frequency, or feature usage/adoption in the City Holdings mobile app.
  Needs an app events table (user id, timestamp, event/feature, platform). Produces active-user
  KPIs, a stickiness ratio, a retention curve, and a feature-adoption read with the weakest
  retention point flagged.
---

# app-usage

The City Holdings shopping / City Rewards app only pays off if people come back and use it. This skill measures engagement three ways — how many are active (DAU/MAU), how sticky they are (do daily users return within the month), and how well cohorts retain over time — plus which features actually get adopted. It separates a big install base from a genuinely engaged one, and shows whether a soft app-order month is an acquisition problem or a retention problem.

## The method
1. **Active users.** DAU = distinct users with ≥1 qualifying event that day; MAU = distinct users over the trailing 28/30 days. Dedupe by user id; define "active" (any open, or a meaningful action) and state it.
2. **Stickiness** = DAU ÷ MAU (as a %). ~50%+ is power-user territory; grocery apps often sit 10–25%. Track the trend, not just the level.
3. **Retention curve.** By signup/first-use cohort, compute D1 / D7 / D30 retention = users active on/after day N ÷ cohort size. The shape (how fast it flattens) matters more than any single point; a plateau = a habitual core.
4. **Frequency.** Sessions/user/period and orders/active-user — engagement depth, not just breadth.
5. **Feature adoption** = distinct users of feature F ÷ active users, and its retention lift (do adopters of the barcode-scan / City Rewards / reorder feature retain better?). Find the "aha" feature correlated with staying.

## Interpretation rules (guardrails)
- **Dedupe by user; define "active".** Never count events or opens as users; state whether "active" = open or = a real action, and the platform split (iOS/Android). State the window (MMT).
- **Real numbers only.** Report actual cohort sizes; a retention % off a tiny cohort is noise — show n. Don't extrapolate a curve past the data you have.
- **Stickiness needs the same window on both sides.** DAU and MAU must use consistent "active" definitions or the ratio lies.
- **Correlation ≠ cause on features.** "Adopters of reorder retain better" may be selection (loyal users adopt more). Flag it; a real test proves causation.
- **MMK when tying to money.** Link active users / feature adoption to orders and MMK revenue for the period when a business case is needed.

## Output shape
- **Engagement KPIs:** DAU, WAU, MAU, stickiness (DAU/MAU) %, sessions/user, orders/active-user.
- **Retention curve:** cohort · size · D1 · D7 · D30 % (table or curve), with the drop-off point flagged.
- **Feature adoption:** feature · adoption % · retention lift vs non-adopters.
- **So-what:** whether to fix onboarding (early drop) or habit (late drop), and which feature to push. Hand off to `cohort-retention` for deeper cohort work or `dashboard-pro`.

## Worked example
> **City Holdings app, last 30 days.** MAU 610,000, DAU 92,000 → **stickiness 15%**. Retention: D1 44%, D7 22%, D30 **11%** — a steep early drop then a flat ~11% habitual core. Reorder-list adopters (28% of actives) retain at D30 **26%** vs 6% for non-adopters; scan-in-store adopters skew to BOPIS.
> **Decision:** the leak is the first week (44%→22%), not the long tail — fix onboarding to reach the reorder feature faster, since reorder is the retention "aha". Getting 10 more points of new users to build a reorder list in week one could lift D30 core materially; stickiness at 15% is fine for grocery but the D7 cliff is the priority, not chasing more installs.

## Related
- `cohort-retention` — full cohort retention and lifetime curves.
- `digital-adoption` — the share of orders that flow through the app.
- `customer-journey` — how app usage links to store and web.
