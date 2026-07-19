---
name: media-coverage
when: on_intent
description: Analyses City Holdings' earned media — mention volume, audience reach, and share-of-voice versus competitors — the communications/PR skill that turns a clippings/monitoring feed into the coverage KPIs the group's comms team reports on.
version: 1
scope: org
category: ESG & Comms
when_to_use: >
  ON INTENT when the user asks about "media coverage / press mentions / how much coverage did we
  get / reach / share of voice / SOV / coverage by outlet or topic". Needs a media-mentions feed
  (outlet, date, reach/circulation, topic, tier, competitor tag). Produces mention volume, total
  reach, share-of-voice, and breakdowns by outlet/topic/tier.
---

# media-coverage

City Holdings' comms team is judged on the earned media the group and its subsidiaries generate. This skill turns a raw monitoring feed (press clippings, online mentions, broadcast logs) into the three coverage KPIs that matter — how much was said, how many people it reached, and how loud the group was versus its competitors — so campaign impact is measured, not guessed.

## The method

1. **Volume.** Count mentions over the period; cut by outlet, topic, business unit, and tier (national / trade / regional). De-duplicate syndicated repeats of one story.
2. **Reach.** `total reach = Σ (outlet audience per mention)` using circulation / unique-visitor / broadcast-audience figures. Reach is potential eyeballs — label it as such, not readership.
3. **Share of voice.** `SOV % = our mentions / (our + competitors' mentions) × 100`, and a reach-weighted SOV using reach instead of counts. Report both; a few high-reach hits beat many small ones.
4. **Prominence weighting.** Weight by tier/position (front-page/headline vs passing mention) so a marquee feature isn't counted equal to a listing.
5. **Trend & drivers.** Δ vs prior period and the stories/topics that drove spikes; tie peaks to campaigns or announcements.

## Interpretation rules (guardrails)

- **Real numbers only.** State the period, the source feed, and the outlet set. No invented mentions or reach.
- **Reach is potential, not actual.** Cite the circulation/UV source; never present reach as people who actually read it.
- **De-dupe syndication.** One wire story in 30 papers is one story amplified — don't inflate volume with reprints.
- **SOV needs a defined competitor set.** Name the competitors compared; SOV is meaningless without the denominator's members listed.
- **Volume without prominence misleads.** Flag whether counts are prominence-weighted; 50 listings ≠ one front-page feature.

## Output shape

- **Headline:** mention volume · total reach · SOV % (count and reach-weighted) · period.
- **Breakdowns:** by outlet tier, by topic/business unit, top individual hits by reach.
- **Trend:** volume + reach over time with campaign markers.
- Hand off to `pr-sentiment` (tone of these mentions), `dashboard-pro` for the live coverage view, `deck-pro`/`pdf-report` for the comms report.

## Worked example

> **June 2026, City Holdings group (national + trade), vs 3 competitors:**
> **412 mentions · 28.4m potential reach · SOV 37% by count but 44% reach-weighted.**
> - The mall-opening feature in the top national daily (front-page, 3.1m circ) drove 11% of total reach from one hit.
> - Syndication removed 60 wire reprints of the earnings note — reported as 1 amplified story.
> - **Decision:** reach-weighted SOV leads competitors even though count is close — the strategy of fewer, higher-tier placements is working; keep prioritising tier-1 features over volume.

## Related

- `pr-sentiment` (skill) — is this coverage positive or negative?
- `crisis-monitoring` (skill) — the same feed, watched for spikes.
- `dashboard-pro` / `deck-pro` (skills) — the coverage dashboard and comms deck.
