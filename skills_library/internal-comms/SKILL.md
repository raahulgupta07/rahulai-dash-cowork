---
name: internal-comms
when: on_intent
description: Measures the reach and engagement of City Holdings' internal messages — how many staff a message reached, opened, and acted on across email, intranet, and app — the communications/PR skill that turns employee-comms platform data into engagement KPIs.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "internal comms / employee communications / did staff read
  the announcement / open rate / internal engagement / reach of our internal message / intranet
  engagement". Needs internal-message stats (audience, delivered, opened, clicked/acknowledged) per
  message/channel/business unit. Produces reach, open, and engagement rates with breakdowns.
---

# internal-comms

City Holdings runs ~20 subsidiaries and thousands of staff; a policy or safety message only works if people actually see and act on it. This skill turns internal-comms platform stats (email, intranet, staff app) into reach, open, and engagement rates by audience and channel — so the comms team knows whether a message landed, and which business units and channels it failed to reach.

## The method

1. **Reach rate.** `reach % = delivered / target audience × 100`. A message can't engage staff it never reached — reach is the first gate. State the audience definition.
2. **Open rate.** `open % = opened / delivered × 100`. Note channel: email opens are pixel-based estimates; intranet/app reads are firmer.
3. **Engagement rate.** `engagement % = engaged / delivered × 100`, where engaged = clicked, acknowledged, completed, or responded — define the action per message.
4. **Segment.** Break reach/open/engagement by business unit, role, and channel to find dead zones (e.g. frontline retail vs head office).
5. **Compare & trend.** Benchmark each message against the rolling average and Δ vs prior; flag messages that under-reach or under-engage.
6. **Acknowledgement gap.** For must-read items (safety, policy), compute the un-acknowledged headcount — the compliance-relevant number.

## Interpretation rules (guardrails)

- **Real numbers only.** State the period, channel, and audience. No invented open/engagement rates.
- **Open ≠ read ≠ understood.** Email opens are pixel estimates (image-blocking undercounts); label them, don't equate an open with comprehension.
- **Reach gates everything.** Never headline an open rate without the reach behind it — a great open rate on a message that reached 40% of staff is a failure.
- **Define "engaged" per message.** Acknowledged, clicked, and completed are different actions — state which counts.
- **Frontline vs desk skews channels.** Retail/depot staff without email need app/SMS — a low open there is a channel-fit problem, not apathy; flag it.

## Output shape

- **Headline:** reach % · open % · engagement % · audience size · period/message.
- **Segment table:** business unit / channel · reach · open · engagement · vs average.
- **Must-read gap:** un-acknowledged headcount for compliance messages.
- Hand off to `deck-pro`/`pdf-report` for the comms-effectiveness report, `dashboard-pro` for the live internal-comms view, `social-impact` where workforce reach overlaps.

## Worked example

> **Q2 2026, City Holdings group safety-policy broadcast:**
> **Reach 78% · open 61% · acknowledged 44% — the frontline gap is the story.**
> - Head office: reach 98%, ack 71%. Retail frontline: reach 52%, ack 19% — most have no work email, message went by email only.
> - 1,120 frontline staff never acknowledged a mandatory safety policy = a compliance exposure, not a comms vanity miss.
> - **Decision:** re-issue the safety policy via the staff app + supervisor cascade for retail/depot audiences; stop sending must-read items email-only.

## Related

- `social-impact` (skill) — shares the workforce/headcount base.
- `pr-sentiment` (skill) — external-tone counterpart to internal engagement.
- `dashboard-pro` / `deck-pro` (skills) — the internal-comms dashboard and report.
