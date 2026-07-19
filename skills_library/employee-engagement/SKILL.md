---
name: employee-engagement
when: on_intent
description: Employee engagement survey analysis for City Holdings HR (~8,000 staff) — engagement/eNPS scores, driver analysis, and unit hotspots. Shows which teams are disengaged and which factors move the score, aggregate and anonymity-safe.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about engagement scores, survey results, eNPS, satisfaction drivers, or which
  teams are disengaged. Data needed: survey responses (respondent unit/company, item scores, favourable flag,
  optional eNPS 0–10, period). Output: engagement %, eNPS, driver ranking, and low-scoring units — anonymity-safe,
  aggregate only with strict small-group suppression.
---

# employee-engagement

City Holdings runs ~8,000 people across retail floors, pharmacies, kitchens and warehouses — an engagement survey
is one of the few group-wide signals of whether that workforce will stay and perform. A single "72% engaged"
headline is useless for action: it hides the store banner that has quietly disengaged and the one driver
(manager, workload, pay-fairness) that would move the most people. This skill reads survey responses to show the
real score, what drives it, and where the group should intervene — without ever exposing an individual respondent.

## The method

1. **Engagement score.** `engagement_% = favourable_responses / valid_responses × 100` on the engagement-index
   items (top-2-box on a 5-point scale). Report group and per unit. Track vs the prior wave for direction.
2. **eNPS (if collected).** `eNPS = %promoters(9–10) − %detractors(0–6)`, range −100..+100. A separate loyalty
   read from the favourability index — report both, don't merge.
3. **Response rate.** `response_% = responses / invited × 100` per unit — a low rate makes a score non-representative;
   caveat any unit below a threshold (e.g. 50%).
4. **Driver analysis.** Correlate each theme (leadership, workload, recognition, pay-fairness, growth) with the
   engagement index; rank by strength × how far the theme itself scores below target. High-impact + low-scoring =
   the fix with the most leverage. (Correlation shows association, not proof — label it.)
5. **Unit hotspots.** Rank companies/departments by engagement, apply a minimum respondent count, and name the
   lowest few with their score gap vs group and their weakest driver.

## Interpretation rules (guardrails)

- **Anonymity is non-negotiable.** Suppress any unit with fewer than 5 respondents (or the survey's stated
  threshold) — never report a score, verbatim, or demographic cut that could identify a person. Say a group was suppressed.
- **Real numbers only; state the wave + response rate.** A score built on 40% response is directional, not fact.
- **Correlation ≠ cause.** Drivers are associated with engagement; frame as "moves with", propose don't assert.
- **Don't compare across scale changes.** A reworded item or new scale breaks the trend — flag, don't plot a false delta.
- **Small units are noisy.** Apply the minimum count before ranking hotspots; label thin units.
- **NULL/blank unit never wins.** Unmapped responses are a data gap, excluded from hotspot ranking.

## Output shape

- **KPIs:** group engagement %, eNPS, response rate, change vs last wave.
- **Tables:** engagement by company/department (ranked, suppressed where thin) · driver ranking (impact × gap).
- **Charts:** driver-impact bar, unit heatmap. Hand off to `dashboard-pro` for the org heatmap, `pdf-report` for
  the leadership readout.
- **So-what:** the 1–2 low units and the top driver to act on, each with its score gap.

## Worked example

> **City Holdings HR — H1 engagement wave, ~8,000 invited, 68% response.**
> Group engagement **71%** (−3 pts vs H2 last year), eNPS **+14**. Top driver by leverage = **recognition**
> (moves strongly with engagement AND scores 58%, the lowest theme). Hotspot: **Seasons kitchen staff, 214
> respondents, 61% engaged** vs group 71, weakest on recognition and workload. Property back-office sits at 79%.
> **Decision:** pilot a shift-level recognition programme in Seasons kitchens and review kitchen staffing ratios;
> closing recognition toward target is the single highest-leverage move group-wide. (Units < 5 respondents suppressed.)

## Related

- `headcount-attrition` (skill) — disengagement usually precedes the exits; read them together.
- `turnover-prediction` (skill) — engagement is a strong flight-risk feature.
- `dashboard-pro` (skill) — renders the engagement + driver heatmap.
