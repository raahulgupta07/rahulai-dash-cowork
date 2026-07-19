---
name: crisis-monitoring
when: on_intent
description: Watches City Holdings' media and social feeds for issue spikes, tracks emerging issues, and measures response time — the communications/PR skill that turns a real-time mentions feed into early-warning signals and crisis-response KPIs.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "crisis / issue monitoring / is something blowing up / mention
  spike / how fast did we respond / what issues are trending against us / reputational risk right
  now". Needs a timestamped mentions feed (volume, sentiment, topic, reach) plus response-action
  timestamps. Produces spike detection, an issue tracker, and response-time metrics.
---

# crisis-monitoring

A reputational issue at any one of City Holdings' subsidiaries can escalate to the group brand within hours. This skill watches the mentions feed for abnormal spikes, tracks each emerging issue from first signal to resolution, and measures how fast the comms team responded — so a brewing crisis is caught early and the response is held to a clock, not to memory.

## The method

1. **Baseline the normal.** Establish expected mention volume and negative-sentiment rate per topic (rolling mean + standard deviation) so "abnormal" is defined, not felt.
2. **Spike detection.** Flag a spike when `volume > mean + k·σ` (k≈2–3) OR negative-mention rate jumps beyond its band within a short window. Weight by reach — a small high-reach spike still matters.
3. **Issue tracking.** For each flagged issue: first-detected time, topic, business unit, peak volume/reach, sentiment, and status (emerging / active / contained / closed). One row per issue, updated over its life.
4. **Response time.** `response time = first official response timestamp − first-detected timestamp`. Track time-to-acknowledge and time-to-resolve against the target SLA.
5. **Trajectory.** Is the issue growing, plateauing, or decaying? Compare current-hour velocity to the spike onset.
6. **Escalation call.** Combine reach, velocity, and sentiment into a severity tag to decide watch vs escalate.

## Interpretation rules (guardrails)

- **Real numbers only.** State the window, the feed, and the baseline period. No invented spike magnitudes or response times.
- **Define the threshold before calling a crisis.** State k/σ or the rule used; a spike is relative to a stated baseline, not a gut feel.
- **Reach and velocity beat raw volume.** A fast, high-reach negative is more urgent than a large slow one — severity must weight both.
- **Correlation isn't causation.** A spike coinciding with a competitor's news or a national event may not be about City Holdings — verify the topic before escalating.
- **Response time needs an unambiguous clock.** State what counts as "detected" and "responded"; don't backfill timestamps.

## Output shape

- **Alert header:** active issues · highest severity · largest spike (×baseline) · window.
- **Issue tracker:** issue · unit · first-detected · peak reach · sentiment · status · response time vs SLA.
- **Trajectory:** volume/reach over time per active issue with the response marker.
- Hand off to `pr-sentiment` (tone drill-down), `media-coverage` (outlet spread), `dashboard-pro` for the live war-room view, `deck-pro`/`pdf-report` for the post-incident review.

## Worked example

> **Live window, City Holdings logistics subsidiary:**
> **1 active issue — SEVERE: depot-noise complaints spiking 4.2× baseline, high local reach.**
> - First detected 09:12 (Facebook + local outlet); mean was 6 mentions/day, now 25 in 3 hours, 78% negative.
> - First official response 12:40 → time-to-acknowledge 3h28m, over the 2h SLA.
> - Trajectory still climbing; same theme as the pr-sentiment driver and the carbon-footprint genset hotspot.
> - **Decision:** escalate to group comms + ESG now; missed the acknowledge SLA — issue a community statement and log the response-time breach for the post-incident review.

## Related

- `pr-sentiment` (skill) — a sentiment collapse is the usual escalation trigger.
- `media-coverage` (skill) — the same feed measured for reach/SOV.
- `dashboard-pro` / `pdf-report` (skills) — the crisis war-room and post-incident review.
