---
name: brand-health
when: on_intent
description: Brand-health tracking for City Holdings retail — awareness, consideration, preference, NPS and their trend over waves for City Mart / Ocean / City Care / Seasons. Pick it for "brand health", "brand awareness trend", "NPS", "how strong is our brand", "brand funnel".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks about brand awareness/consideration/preference, NPS, or brand
  perception trend across survey waves for a City Holdings banner. Needs brand-tracker survey
  data (wave, brand, metric, respondent segment) and ideally competitor brands in the same
  waves. Produces a brand-funnel + NPS trend readout with a where-to-act call.
---

# brand-health

Brand health is a slow-moving asset that only shows up in the numbers wave over wave — a single survey is a snapshot, the trend is the signal. For City Holdings, tracking how many Yangon shoppers are aware of City Care, how many would consider Ocean over a competitor, and whether Seasons' NPS is drifting tells you whether marketing is building the franchise or just renting sales through promotions.

## The method
1. **Build the brand funnel per wave.** awareness % → consideration % → preference % → usage %, each as a share of the survey base. State the base (city, segment, n).
2. **Conversion between stages.** consideration ÷ awareness, preference ÷ consideration — a wide top and thin middle means people know you but won't pick you (a positioning problem, not an awareness one).
3. **NPS.** NPS = % promoters (9-10) − % detractors (0-6), on the 0-10 recommend question. Report the promoter and detractor split, not just the net.
4. **Trend, wave over wave.** Change vs prior wave AND vs same wave last year; a 2-point move inside the margin of error is noise, not a trend.
5. **Benchmark vs competitors.** Same metric, same wave, same base for rival banners — brand health is relative; +3 awareness means little if the category leader gained +8.
6. **Segment cut.** Split by city, age, loyalty vs non-loyalty to find where the brand is strong vs eroding.

## Interpretation rules (guardrails)
- **Trend over snapshot.** One wave is a point; quote direction and magnitude across ≥3 waves before calling a shift.
- **Respect the margin of error.** With n respondents, a swing within ±1.96×√(p(1−p)/n) is not a real change — state n and don't over-read small moves.
- **NPS is a net of two tails.** Always show promoters and detractors separately; the same NPS can hide very different brand dynamics.
- **Real numbers only; state the wave, base and n.** Don't fabricate perception figures or fill missing waves.
- **Minimum sample.** Need n≥100 per segment cut (ideally 200+) before reporting a segment number; flag thin cells.

## Output shape
- **Brand funnel per wave:** awareness → consideration → preference → usage %, with stage conversions.
- **NPS line:** NPS · % promoters · % detractors · trend vs last wave / last year.
- **Trend chart:** each metric across waves, brand vs top competitor.
- **So-what:** which stage is leaking and where to invest (awareness media vs positioning vs experience). Hand off to `dashboard-pro` for a tracker dashboard, or `pdf-report` for the brand review.

## Worked example
> **City Care brand tracker, 4 quarterly waves, Yangon, n≈600/wave.**
> Awareness 71%→74%→75%→76% (steady climb), but consideration stuck at 38%→39%→37%→38% → the awareness→consideration conversion is only ~50% and flat. NPS 22 → 18 (promoters 41%→38%, detractors 19%→20%) while the leading pharmacy chain's NPS held at 31.
> **Decision:** the problem is not awareness (three-quarters already know City Care) but consideration and a softening NPS — reallocate spend from reach-building to reasons-to-choose (range/price credibility) and dig into the rising detractors (likely stock availability); an awareness campaign here would waste money on a stage that's already won.

## Related
- `market-research` — synthesise the survey/segment insight this trends.
- `competitor-analysis` — benchmark brand metrics and share against rivals.
- `customer-lifetime-value` — connect brand preference to retained, higher-LTV customers.
