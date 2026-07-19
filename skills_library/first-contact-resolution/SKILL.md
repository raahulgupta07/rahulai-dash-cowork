---
name: first-contact-resolution
when: on_intent
description: Measures First Contact Resolution (FCR) and the repeat-contact rate — the share of customer issues solved on the first touch — for City Holdings customer service across call center, stores, pharmacy, and online support.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about FCR, first-call/first-contact resolution, repeat
  contacts, "how often do customers have to come back", reopen rate, or callback volume.
  Needs a contacts/tickets table (customer id, contact timestamp, issue, resolved flag);
  produces the FCR rate, the repeat-contact rate, and where repeats concentrate.
---

# first-contact-resolution

FCR is the efficiency-and-loyalty double: an issue solved on the first contact costs City Holdings one interaction instead of three, and a customer who is made whole once trusts the brand more than one who has to chase it. A low FCR quietly inflates call-center volume, pharmacy queue time, and churn all at once. This skill measures how often the first touch actually resolves the problem and shows where repeats pile up.

## The method

1. **Define a "contact" and a "resolution".** State the period and channel. A resolution = the issue did not generate a follow-up contact from the same customer about the same issue within a window (commonly 7 days).
2. **FCR** = issues resolved on the first contact ÷ total issues × 100. Numerator counts distinct issues with exactly one contact (or an explicit `resolved_first=true` flag) in the window.
3. **Repeat-contact rate** = issues with ≥2 contacts ÷ total issues × 100 (the complement of FCR when measured on the same base). Also report average contacts-per-issue.
4. **Segment** — compute FCR by channel, issue category, agent/team, and store; rank the low-FCR segments by repeat volume.
5. **Trend** — FCR by month; a falling FCR precedes a rising contact volume, so watch it as a leading indicator.

## Interpretation rules (guardrails)

- **Real numbers only.** Compute from the actual contact log; never estimate an FCR. State the period, the resolution window, and the base count.
- **Fix the repeat window.** FCR is meaningless without the follow-up window — a 24h window and a 30-day window give very different numbers; state it every time.
- **Match issues, not just customers.** A customer contacting twice about two different things is not a repeat; pair contacts on the same issue/ticket thread.
- **Minimum sample.** Don't report a per-agent or per-store FCR below ~30 issues — label low-sample segments indicative only.
- **PII care.** Report at agent/team/segment level; never expose the customer's contact history externally.

## Output shape

- **Headline:** FCR %, repeat-contact %, avg contacts/issue, period, base count, trend vs prior.
- **Segment table:** FCR by channel/category/agent ranked worst-first, each with sample size and repeat volume.
- **So-what:** which low-FCR segment, if lifted to target, removes the most repeat contacts.
- Hand off to `contact-center` for the volume/AHT impact, `dashboard-pro` / `pdf-report` for the review.

## Worked example

> **Call center, last quarter, 18,900 issues, 7-day repeat window.**
>
> **FCR 68%, repeat-contact 32%, 1.5 contacts/issue — FCR down 4 pts.**
> - Repeats concentrate in "prescription refill status" (FCR 41%) and "order changed after placement" (FCR 55%).
> - **So what:** lifting refill-status FCR to 70% removes ~2,300 repeat calls/quarter — give agents live City Care refill status instead of a callback promise.

## Related

- `contact-center` (skill) — the volume/AHT/SLA that repeats inflate.
- `complaint-analysis` (skill) — which issue categories fail on first contact.
- `service-ticket` (skill) — reopen rate and resolution time on tickets.
