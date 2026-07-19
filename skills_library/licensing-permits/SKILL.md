---
name: licensing-permits
when: on_intent
description: Maintain City Holdings' licence and permit inventory across outlets and entities — type, issuer, validity, expiry and renewal status — and surface what's expiring, lapsed or blocking operations. Pick this for "which licences expire soon", "any lapsed permits", "renewals due by outlet", or "licence coverage".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about business licences, permits or registrations — inventory, expiry,
  renewals — across outlets, sites or entities. Needs a licence register (licence, type, issuer, entity,
  outlet, issue date, expiry date, status, renewal lead time). Produces a licence inventory with an
  expiry/renewal action list by outlet — an operational compliance read, NOT legal advice on licensing law.
---

# licensing-permits

For a group that operates retail outlets, warehouses and regulated businesses, a lapsed licence isn't
paperwork — it can shut a site. The risk is scale and dispersion: hundreds of licences across dozens of
outlets, each with its own expiry and issuer, and one silently expired trading permit that stops a store
trading. This skill keeps City Holdings' licence inventory current and sorts every licence by how soon it
needs renewing, per outlet, so "we're licensed" becomes "6 licences expire in 30 days, 1 already lapsed at
the Mandalay outlet".

## The method
1. **Inventory every licence/permit** — type (trading, food/health, fire/safety, signage, import, liquor,
   environmental), issuer, the holding entity, and the outlet/site it covers. State the source register.
2. **Validity check** — issue date, expiry date, and status active / **expiring** / **lapsed** /
   in-renewal / not-required. Derive expiring/lapsed from dates, not a stale status field.
3. **Renewal clocks** — days-to-expiry and days-to-start-renewal (expiry − renewal lead time − today).
   Renewal lead time is per licence type (some need 60–120 days of processing); state the assumption.
4. **Bucket by expiry** — **lapsed / ≤30 / 31–60 / 61–90 / >90 days**; a lapsed operating-critical licence
   is a HIGH flag regardless of value.
5. **Coverage check per outlet** — does each operating outlet hold the full set of licences its activity
   requires? A **missing** required licence is worse than an expiring one — flag the coverage gap.

## Interpretation rules (guardrails)
- Real licences, issuers and dates only; **never fabricate an expiry date, a licence number, or an active
  status**. A missing expiry date is a finding ("can't manage this renewal"), not "assume valid".
- **State the as-of date**; a licence read is only true for the day it runs.
- Distinguish **expiring** (renew in time) from **lapsed** (already operating without cover — escalate) from
  **missing** (never held — the worst, a coverage gap).
- This is **operational compliance, NOT legal advice** — whether a specific licence is legally required for
  a given activity, or the consequence of operating without it, is legal's determination; flag it, don't rule.
- Rank by operational criticality × imminence — a trading permit that stops a store outranks a signage
  permit; never let a near-term operating-critical lapse sit in a low bucket.

## Output shape
- **Licence inventory:** each licence → type, issuer, entity, outlet, expiry, status, renewal clock.
- **Action list by outlet:** lapsed + expiring (operating-critical first) → recommended step + owner.
- **Coverage gaps:** outlets missing a required licence for their activity.
- **So-what:** the lapsed/imminent operating-critical licences to renew this week.
- Hand off to `pdf-report` (renewal memo) / `excel-workbook` (the register) / `dashboard-pro`.

## Worked example
> **"Which outlet licences need action?"** 214 licences across 38 outlets: **1 lapsed, 6 expire in 30
> days**. Lapsed: the **Mandalay flagship food-hygiene permit, expired 9 days ago** — outlet operating
> without cover (**HIGH — escalate to legal + operations now**). Expiring ≤30d: 3 trading permits + 2 fire
> certificates + a liquor licence (renewal processing needs ~45 days — already tight). Coverage gap: a new
> Yangon outlet has no signage permit on file. **Finding + action:** renew the Mandalay hygiene permit
> immediately and start the 3 trading-permit renewals today given the lead time; confirm the Yangon signage
> permit. Operational read — legal to confirm requirement and any lapse consequence.

## Related
- `regulatory-compliance` — the statutory obligations these licences evidence.
- `contract-lifecycle` — the same expiry/renewal discipline applied to contracts.
- `lease-expiry` — the property-lease sibling with the same clock logic.
