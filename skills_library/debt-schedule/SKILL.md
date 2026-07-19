---
name: debt-schedule
when: on_intent
description: Build City Holdings' debt & loan schedule — outstanding balances by facility, interest and principal due, maturity profile, and blended cost of debt across banks and currencies. Treasury/cash tool. Pick this when someone asks "what's our debt", "loan repayment schedule", "interest due", "maturity profile", or "cost of debt".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about the group's borrowings / loan or facility schedule / interest &
  principal due / debt maturities or refinancing wall / weighted cost of debt, for an entity or the group.
  Needs per-facility principal outstanding, rate, drawdown/maturity dates, and repayment terms (MMK, note
  currency). Produces a facility-level schedule, a maturity profile, and blended cost of debt.
---

# debt-schedule

Debt is a scheduled cash obligation, not a static balance. City Holdings borrows across several banks
(term loans, overdrafts, LC/trade lines) in MMK and some hard currency; each carries an interest cost and
a repayment calendar that `liquidity-forecast` must fund. This skill lays out every facility — what's owed,
what falls due when, and what it all costs — so refinancing and maturities are managed before they bite.

## The method
1. **Facility inventory.** List each loan: lender, type, currency, drawn principal, undrawn availability,
   rate (fixed/floating + margin), start and maturity date.
2. **Interest due.** Per period `Interest = Principal_outstanding × annual_rate × days/365` (or the
   facility's day-count); floating = base rate + margin at the reset.
3. **Principal & amortisation.** Schedule principal repayments (bullet at maturity, or amortising
   instalments); `Closing principal = Opening − principal repaid + new draws`.
4. **Maturity profile.** Bucket outstanding principal by when it matures (≤1yr / 1–2yr / 2–3yr / 3yr+).
   A cluster of maturities in one window = refinancing (rollover) risk.
5. **Cost of debt.** `Weighted avg cost = Σ(balance × rate) / Σ balance`. Compare facilities — the
   overdraft is usually the dearest money and the first to repay from a sweep.
6. **Roll to cash + covenants** — feed interest + principal into `liquidity-forecast`, and the leverage/
   coverage inputs into `covenant-compliance`.

## Interpretation rules (guardrails)
- Real numbers only per facility; state the as-of date (balances and accrued interest are date-sensitive).
- **Balance ≠ cost** — always pair outstanding principal with its rate; the cheapest-looking balance can be
  the dearest debt.
- Currency = MMK; show FX-denominated loans in original currency AND MMK at a stated rate, and flag the
  revaluation/repayment FX risk to `fx-exposure`.
- **Floating rates are assumptions** — state the base rate used and that future resets are estimates, not
  facts; don't present a projected rate as certain.
- Maturity profile must reconcile to total outstanding principal; a bullet due within 12 months is
  current, not long-term.
- Never fabricate a facility balance or an accrual; an unconfirmed drawdown is flagged, not assumed.

## Output shape
- A facility table: lender × type × (currency, outstanding, rate, next payment, maturity) + group total.
- A maturity-profile bar (principal by year bucket) highlighting the nearest refinancing wall.
- KPI tiles: total debt, net debt (with `cash-position`), weighted cost of debt, interest due this period,
  principal due next 12 months.
- For a file, hand off to `excel-workbook` (amortisation schedule) or `pdf-report` / `dashboard-pro`.

## Worked example
> **"What does our debt cost and when does it mature?"** Group debt = 24bn MMK across 6 facilities: a 15bn
> term loan @11.5% (bullet in 26 months), 6bn amortising @12%, and 3bn of overdrafts @13.5%. Weighted cost
> of debt = 11.9%; interest this quarter = ~710m. The 15bn term loan is the whole 1–2yr maturity bucket — a
> single refinancing wall. **Decision:** repay the 3bn overdraft first (dearest money) from the Pahtama
> sweep, and open refinancing talks on the 15bn term loan 6+ months ahead of maturity. Feed the payment
> calendar into `liquidity-forecast`.

## Related
- `covenant-compliance` — uses this debt (net debt, interest) for the leverage and coverage ratios.
- `liquidity-forecast` — funds the interest + principal payments this schedule times.
- `fx-exposure` — for foreign-currency facilities, the revaluation and repayment FX risk.
