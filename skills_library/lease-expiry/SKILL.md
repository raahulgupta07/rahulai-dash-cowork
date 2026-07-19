---
name: lease-expiry
when: on_intent
description: Lease-expiry and renewal-risk analysis for City Properties / City Ventures — WALE, leases expiring in N months, renewal exposure, and void risk. Shows City Holdings which income is about to come up for renewal and how exposed each asset is.
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about lease expiries, WALE, leases expiring in the next N months,
  renewal exposure, income at risk, or void/vacancy risk. Data needed: a lease table (tenant, asset,
  start/end date, contracted rent, break clauses). Output: WALE, an expiry ladder, and the income
  and sqft at risk per window, worst assets named.
---

# lease-expiry

Every lease in a City Properties / City Ventures asset is a countdown to a renegotiation or a void.
This skill measures how long the portfolio's income is contracted for (WALE), when it rolls off, and
how much rent and space is exposed in each window — so the leasing team renews the big expiries early
instead of discovering a dark anchor the month it goes empty.

## The method

1. **WALE (weighted average lease expiry).** Weight each lease's remaining term by its income:
   `WALE_yrs = Σ(rent_i × years_to_expiry_i) / Σ(rent_i)`. Income-weighted, not a simple count —
   one large anchor moves it far more than many kiosks. Report per asset and portfolio.
2. **Expiry ladder.** Bucket leases by time-to-expiry: ≤3m / ≤6m / ≤12m / 12–24m / 24m+. Per bucket
   sum `expiring_rent (MMK/yr)` and `expiring_sqft`. This is the renewal workload calendar.
3. **Renewal exposure.** `exposure_% = expiring_rent_next_12m / total_contracted_rent × 100`. High
   exposure = a lot of income up for renegotiation soon = pricing and retention risk concentrated.
4. **Void risk.** For near-term expiries, flag those with no renewal/heads-of-terms recorded and
   estimate the void: `void_cost = monthly_rent × expected_void_months` (state the void assumption).
   Anchors and single-tenant floors are the high-severity voids.
5. **Break clauses.** Treat an exercisable near-term break as an effective expiry for risk — don't
   let a 2028 end date hide a 2026 break option.

## Interpretation rules (guardrails)

- **Income-weight, always.** A count of expiries hides that 60% of the risk sits in two leases.
- **Real dates only.** Missing end_date → exclude from WALE and flag "term unknown"; never assume a
  term to fill the ladder.
- **State the reference date.** "Expiring in 6 months" is meaningless without today's date — print it.
- **Break ≠ ignore.** A within-window break clause counts as at-risk income.
- **Void is an estimate, labelled.** State the void-months assumption; don't present a modelled void
  cost as a booked number.

## Output shape

- **KPIs:** portfolio WALE (yrs), % income expiring next 12m, MMK + sqft in the ≤6m bucket.
- **Expiry ladder table:** window · leases · MMK/yr expiring · sqft · % of portfolio income.
- **So-what:** the top 2–3 near-term expiries by income (with void cost if unrenewed) to secure first.
- Hand off to `dashboard-pro` for the ladder chart, `pdf-report` for a leasing committee pack.

## Worked example

> **City Ventures — expiry review, ref date 1 Jul.**
> Portfolio WALE **3.1 yrs**; **22% of income (MMK 1.9bn/yr) expires within 12 months**, concentrated
> in the ≤6m bucket: the Junction East anchor (MMK 470m/yr, 2,600 sqft, no heads-of-terms) plus two
> F&B units. At an assumed 4-month void the anchor alone risks **~MMK 157m** of lost rent.
> **Decision:** open anchor renewal now — securing that one lease cuts 12-month exposure from 22% to
> ~16% and removes the largest single void on the book.

## Related

- `rent-roll` (skill) — the contracted rent each expiring lease carries.
- `occupancy-yield` (skill) — today's occupancy vs the void these expiries threaten.
- `pdf-report` (skill) — formats the leasing-committee expiry pack.
