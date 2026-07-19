---
name: contract-lifecycle
when: on_intent
description: Track City Holdings' contract portfolio through its lifecycle — draft, in-review, active, expiring, renewing, expired, terminated — and surface what needs action by renewal lead time and expiry bucket. Pick this for "what's expiring", "renewals due", "contract pipeline", or "which agreements need action this quarter".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about contract status, renewals, expiries, or the contracts pipeline across
  legal/procurement/property. Needs a contracts register with status, effective/expiry dates, renewal type
  and notice period. Produces a lifecycle pipeline + an expiry/renewal action list bucketed by lead time —
  an operational read of the portfolio, not a legal opinion on any one contract.
---

# contract-lifecycle

Contracts don't fail loudly — they lapse. An auto-renew fires because no one gave notice; a critical
supply agreement expires with no successor signed. This skill runs City Holdings' whole contract register
through its lifecycle and sorts every agreement by how soon it needs a human decision, so "we have 800
contracts" becomes "23 need action in the next 90 days, 4 of them auto-renew if we do nothing".

## The method
1. **Assign each contract a status** — draft / in-review / active / expiring-soon / renewing / expired /
   terminated. Derive expiring-soon and renewing from dates, don't trust a stale status field alone.
2. **Compute the clocks** — days-to-expiry (expiry_date − today) and days-to-renewal-notice
   (expiry_date − notice_period − today). The notice clock is the one that actually bites.
3. **Bucket by lead time** — **≤30 / 31–60 / 61–90 / 91–180 / >180 days**. Default renewal lead time = 90
   days; anything inside it is on the action list.
4. **Split by renewal mechanism** — **auto-renew** (does nothing = renews; missing the notice window is the
   risk) vs **notice-to-renew** (does nothing = lapses; the risk is a gap in cover). Treat them oppositely.
5. **Rank the action list** — by contract value (MMK) × criticality × urgency (nearest clock first), so the
   scarce legal/procurement time goes to the contracts that matter.

## Interpretation rules (guardrails)
- Real dates and values only; **state the as-of date** — a lifecycle read is only true for the day it's run.
- **Never fabricate an expiry or renewal date.** A missing date is itself a finding ("no expiry captured —
  can't manage this contract") — flag it, don't guess.
- Currency **MMK**; rank by value but never let a big number bury a near-term small-value auto-renew.
- This is portfolio operations, **not legal advice** — whether to renew/renegotiate/exit is management's
  and legal's call; the skill surfaces the deadline and the exposure, not the decision.
- An auto-renew inside its notice window and a critical contract about to lapse are the two highest-signal
  states — never let either sit in a lower bucket because a status field said "active".

## Output shape
- **Lifecycle pipeline:** count + MMK value by status (draft→terminated), one line each.
- **Action list:** contracts inside the lead time → counterparty, value, expiry, notice-clock, renewal type,
  recommended next step (give notice / renegotiate / let lapse / start RFP).
- **So-what:** the handful that auto-renew or lapse if nobody acts this month.
- Hand off to `pdf-report` (renewal memo) / `excel-workbook` (the register) / `dashboard-pro`.

## Worked example
> **"What contracts need action this quarter?"** 812 active contracts; **23 inside 90 days**. ≤30 days: 4 —
> incl. a **1.8bn MMK Yangon DC lease that auto-renews 5 yrs** if no notice in 12 days (act now), and a
> logistics supply contract that **lapses** in 20 days with no successor (cover gap). 31–90 days: 19,
> ranked by value. **Finding + action:** decide the DC lease notice this week; kick off the logistics RFP
> immediately; the other 19 go to legal/procurement queues by clock. Operational read — not legal advice.

## Related
- `contract-analysis` — the term/clause detail behind each contract in the pipeline.
- `obligation-tracking` — the deliverables that run during a contract's active life.
- `lease-expiry` / `vendor-payment-terms` — property and supplier siblings feeding the register.
