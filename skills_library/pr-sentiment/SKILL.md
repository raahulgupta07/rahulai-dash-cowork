---
name: pr-sentiment
when: on_intent
description: Measures the tone of City Holdings' media and social coverage — positive/negative/neutral share, a net sentiment score, and the drivers behind it — the communications/PR skill that turns a classified mentions feed into reputation KPIs.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "sentiment / how is our coverage tone / positive vs negative
  press / are people saying good things / what's driving negative sentiment / reputation trend".
  Needs a mentions feed with a sentiment label per item (positive/negative/neutral) plus topic and
  reach. Produces sentiment split, net sentiment score, drivers, and trend.
---

# pr-sentiment

Volume tells City Holdings how much was said; sentiment tells it whether that coverage helps or hurts the group's reputation. This skill turns a tone-classified mentions feed into a defensible net sentiment score and — more usefully — the topics and outlets driving the negatives, so the comms team can act on causes, not just watch a number.

## The method

1. **Classify.** Ensure every mention carries a tone label (positive / negative / neutral) and confidence. State how tone was assigned (model / analyst / hybrid).
2. **Share split.** `positive % / negative % / neutral %` of mentions over the period.
3. **Net sentiment score.** `net = (positive − negative) / total × 100`, range −100…+100. Also compute a reach-weighted net so a high-reach negative outweighs a small positive.
4. **Drivers.** Group negatives by topic/outlet → rank the themes contributing most negative mentions (and reach). This is the actionable output.
5. **Trend & anomalies.** Net sentiment over time; flag any sharp drop and tie it to its driving story (hand-off point to crisis-monitoring).
6. **Segment.** Cut by business unit and channel (press vs social) — social often runs more negative and moves faster.

## Interpretation rules (guardrails)

- **Real numbers only.** State the period, the feed, and the tone-classification method. No invented sentiment percentages.
- **Report confidence and let neutral be neutral.** Don't force ambiguous mentions into positive/negative to sharpen the score; flag low-confidence tone.
- **Reach-weight the score.** One viral negative can outweigh dozens of small positives — show both raw and reach-weighted net.
- **Lead with drivers, not the headline number.** A net score is a symptom; the topic driving negatives is the decision.
- **Sarcasm/local-language nuance flags an estimate.** Myanmar-language and social mentions are harder to classify — note the caveat.

## Output shape

- **Headline:** positive/neutral/negative split · net sentiment score (raw + reach-weighted) · Δ vs prior · period.
- **Drivers table:** negative themes ranked by mention count and reach, with example outlets.
- **Trend:** net sentiment over time with story markers.
- Hand off to `crisis-monitoring` (if a spike/drop), `media-coverage` (the volume behind it), `dashboard-pro`/`deck-pro` for the reputation view.

## Worked example

> **June 2026, City Holdings group (press + social):**
> **Positive 41% / Neutral 44% / Negative 15%; net +26, but reach-weighted net +8 — a negative outweighs.**
> - Driver #1 of negatives: the two new logistics depots' diesel-genset noise complaints (local outlets + Facebook), 60% of negative reach.
> - Press ran net +34; social ran net −4 and moved faster.
> - **Decision:** headline sentiment looks healthy, but the reach-weighted gap and the genset-noise theme are the real signal — brief the ESG team (this is the same depot issue as the carbon hotspot) and pre-empt with a community statement.

## Related

- `media-coverage` (skill) — the mention volume/reach these tones sit on.
- `crisis-monitoring` (skill) — where a sentiment collapse escalates.
- `dashboard-pro` / `deck-pro` (skills) — the reputation dashboard and comms deck.
