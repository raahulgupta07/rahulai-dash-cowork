---
name: turnover-prediction
when: on_intent
description: Flight-risk / turnover-prediction analysis for City Holdings HR (~8,000 staff) — a transparent risk score per group from tenure, engagement, absence, pay-position and rating signals. Surfaces the highest-risk segments so retention effort targets where exits are likely, aggregate only.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about flight risk, who's likely to leave, attrition prediction, or retention
  targeting. Data needed: employee features (tenure, unit, engagement, absence, pay vs band midpoint, rating,
  time-since-promotion) plus historical leaver labels if available. Output: risk scores banded by segment, the
  driving factors, and the high-risk segments — PII-safe, aggregate only.
---

# turnover-prediction

Losing a trained City Mart supervisor, a City Care pharmacist or a Seasons chef costs weeks of hiring, ramp and
lost cover — and by the time someone resigns it's too late to act. This skill turns the signals the group already
holds (tenure, engagement, absence, pay position, rating, time-since-promotion) into a transparent flight-risk
score, surfaced by segment so retention effort and budget go to the roles and units most likely to bleed talent —
not spread thin across everyone. It is a targeting aid for HR, never an automated verdict on a person.

## The method

1. **Assemble features.** Per employee: tenure band, unit, engagement (if surveyed), unplanned absence (Bradford),
   pay vs band midpoint (`pay_ratio = pay / band_mid`), last rating, months-since-last-promotion. Each is a known
   attrition correlate.
2. **Score risk.** If labelled leaver history exists, fit a simple, explainable model (logistic regression / scored
   weights) → `risk_prob ∈ [0,1]`. If not, use a transparent additive rubric (points per risk factor) → a 0–100
   index. **Prefer explainable over black-box** — HR must see WHY a segment scores high.
3. **Band, don't rank people.** Bucket into Low/Medium/High and **aggregate to segment** (unit × role × tenure) —
   report the share of each segment at high risk, not individual scores.
4. **Driver attribution.** For each high-risk segment, name the top 2–3 contributing factors (e.g. below-midpoint
   pay + no promotion in 3 years + low engagement) so the intervention is obvious.
5. **Validate honestly.** If a model is used, report its accuracy on held-out leavers (precision/recall or lift vs
   base rate) and the base attrition rate — a score no better than chance gets said so.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never present or export an individual flight-risk score, name, or a cut small
  enough to identify one — this is high-sensitivity. Report at segment level; suppress segments below a threshold
  (< 5) and say so. Risk scores must not feed adverse individual action.
- **Explainable, not black-box.** Always show the driving factors; an unexplained score is not actionable or fair.
- **Correlation, not destiny.** A high score means "this segment tends to leave", not that a person will — frame
  it as where to invest retention, never as pre-judging individuals.
- **Real numbers only; state the base rate and validation.** A prediction without the base attrition rate is unreadable.
- **Guard against bias.** Do not use protected characteristics as features; check drivers aren't proxies for them.
- **NULL/thin segments never win.** Missing-feature or tiny segments are excluded, flagged as data gaps.

## Output shape

- **KPIs:** group base attrition %, share of workforce in the high-risk band, # high-risk segments, model lift (if modelled).
- **Tables:** high-risk segments (unit×role×tenure) with % high-risk + top drivers · factor-importance list.
- **Charts:** risk-by-segment heatmap, driver-importance bar. Hand off to `dashboard-pro` for the risk heatmap,
  `pdf-report` for the retention board readout.
- **So-what:** the 1–2 segments to protect first and the retention lever (pay/promotion/engagement), with counts.

## Worked example

> **City Holdings HR — flight-risk read, group base attrition 14%.**
> A transparent scored rubric flags **21% of the workforce as high-risk**, heavily concentrated in **City Care
> pharmacy assistants at 2–3 years tenure** where three drivers stack: pay ~8% below band midpoint, no promotion
> in 30+ months, and below-group engagement. Historical validation: the high band captures ~2.3× the base leaver
> rate (real lift). Corporate finance scores low. **Decision:** run a targeted pay-position and progression review
> for the pharmacy-assistant segment — a focused fix on ~140 people addresses the bulk of predicted exits far
> cheaper than a group-wide raise. (Segments < 5 suppressed; no individual scores surfaced.)

## Related

- `headcount-attrition` (skill) — the actual leaver history that labels and validates the model.
- `employee-engagement` (skill) — supplies a key predictive feature.
- `compensation-benchmark` (skill) — pay-position, a top driver, and the lever to fix it.
