---
name: loyalty-program
when: on_intent
description: Loyalty programme analytics for City Holdings retail — City Rewards enrolment, active rate, points redemption and the INCREMENTAL spend loyalty members drive over non-members. Pick it for "loyalty performance", "redemption rate", "are loyalty members spending more", "City Rewards analysis", "points liability", "member vs non-member".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks how the City Rewards loyalty programme is performing — enrolment,
  active/engaged rate, redemption, or the incremental value of members. Needs member roster
  (enrol date, status), points earned/redeemed, and member vs non-member transaction data.
  Produces an enrolment-engagement-redemption + incremental-spend readout with a programme call.
---

# loyalty-program

A loyalty programme is only worth its cost if members spend *more than they would have without it* — enrolment and points are inputs, incremental margin is the output. For City Holdings' City Rewards spanning City Mart, Ocean, City Care and Seasons, this skill measures how many members are actually active, how much of the points liability is being redeemed, and — the real question — whether membership changes behaviour or just discounts customers who'd shop anyway.

## The method
1. **Enrolment & active rate.** total members, new enrolments/period, and active rate = members with ≥1 transaction in the window ÷ total members. A big base that's mostly dormant is a liability, not an asset.
2. **Engagement.** points-earning transactions per active member, share of banner sales on a loyalty card (identified-sales %), and card-linkage rate at checkout.
3. **Redemption.** redemption rate = points redeemed ÷ points issued; breakage = unredeemed/expired points. Track the outstanding points liability (points × redemption cost) — a real balance-sheet number.
4. **Incremental spend (the core).** Compare members vs a matched non-member cohort (or pre-enrolment vs post-enrolment of the same customers): incremental = member_spend − matched_baseline. Attribute margin, not gross spend. Control for the fact that heavier shoppers self-select into loyalty.
5. **Programme economics.** incremental_margin − (reward cost + running cost) = net programme value; also per-member LTV uplift (ties to `customer-lifetime-value`).
6. **Segment it.** By tier, banner, and recency — find the tiers where loyalty genuinely lifts spend vs where it just gives margin away.

## Interpretation rules (guardrails)
- **Incremental, not gross.** Members spend more partly because bigger spenders join — use a matched cohort or pre/post-enrolment lift, never raw member-vs-all-shoppers.
- **Active rate over headline members.** Report the active/engaged base; "2 million members" means little if half are dormant.
- **Account for breakage and liability.** Report redemption AND outstanding points liability (MMK) — unredeemed points are a cost that lands later.
- **Real numbers only; MMK; state the period, cohort and matching method.** Don't fabricate a non-member counterfactual — flag when matching data is thin.
- **Minimum sample.** Need a credible matched cohort (or pre/post window) and ≥50 members per segment before quoting incremental lift.

## Output shape
- **Enrolment/engagement KPIs:** members · new enrolments · active rate · identified-sales % · card-linkage %.
- **Redemption:** points issued/redeemed · redemption rate · breakage · **points liability (MMK)**.
- **Incremental value:** matched baseline · member spend · **incremental margin (MMK)** · net programme value.
- **Segment table:** tier/banner · active % · incremental lift · verdict.
- **So-what:** where loyalty pays and where it's giving margin away; redemption/liability actions. Hand off to `customer-lifetime-value` for member LTV and `dashboard-pro` / `pdf-report` for the report.

## Worked example
> **City Rewards, one quarter.**
> 2.1m members, active rate 46% (966k transacted), identified-sales 58% of banner revenue. Points issued 1.9bn, redeemed 61% → outstanding liability ≈ MMK 210m. Matched cohort: members spent MMK 38m more/quarter than lookalike non-members, but ~60% of that gap was pre-existing (self-selection); true **incremental margin ≈ MMK 9m/quarter** after reward + running cost of MMK 6.5m → net programme value ≈ MMK 2.5m.
> **Decision:** the programme is net-positive but thin, and half the base is dormant — the win is in activation, not enrolment: run a targeted reactivation on the 54% inactive members (where incremental headroom is largest) and address the low 61% redemption (points that never get spent don't change behaviour but still book as liability). Stop reporting gross member spend — it triples the programme's apparent value.

## Related
- `customer-lifetime-value` — member LTV and LTV:CAC uplift.
- `rfm-segmentation` — tier members by recency/frequency/monetary.
- `promo-effectiveness` — incremental measurement of member offers.
