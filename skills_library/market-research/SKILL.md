---
name: market-research
when: on_intent
description: Market-research synthesis for City Holdings retail — turn survey and segment data into decision-ready insight (segment sizing, driver analysis, preference, satisfaction) for City Mart / City Care / Seasons. Pick it for "survey results", "market research", "customer segments", "what do customers want", "satisfaction survey", "segment insight".
version: 1
scope: org
category: Marketing
when_to_use: >
  ON INTENT when the user asks to make sense of survey or market-research data — segment sizing,
  key drivers, preferences, satisfaction, or unmet needs — for a City Holdings banner. Needs
  survey responses (respondent, questions, scores, segment/demographic fields) and the sampling
  frame. Produces a segment + driver insight synthesis with a positioning/action call.
---

# market-research

Survey data is a pile of answers until someone turns it into a decision — how big is each customer segment, what actually drives their choice and satisfaction, and where the unmet need is. This skill synthesises City Holdings' shopper research into that decision layer: sizing the segments, ranking the drivers, and separating what customers *say* matters from what statistically *predicts* their behaviour.

## The method
1. **Check the sample.** Report base size, sampling frame, and response rate; weight to the population where the sample skews (city, age, income). An unrepresentative sample answers the wrong question confidently.
2. **Size the segments.** Segment share of the base (and, weighted, of the market); profile each by demographics, behaviour and value. State n per segment.
3. **Driver analysis.** Rank what drives the outcome (choice, satisfaction, NPS) — correlate/regress attribute ratings against the outcome. Stated importance ("what matters to you") often disagrees with derived importance (what predicts behaviour); report both and lead on derived.
4. **Preference & satisfaction.** Top-2-box scores per attribute, satisfaction gaps (importance high + performance low = priority to fix), and preference shares between options/brands.
5. **Unmet needs & verbatims.** Theme open-ended responses; quantify how many raise each theme — anecdote becomes evidence only with a count.
6. **Synthesise to a decision.** Collapse findings into a few "so-what" statements tied to a marketing/range/positioning action, each traceable to a number.

## Interpretation rules (guardrails)
- **Representative sample or state the caveat.** Weight or flag skew; never present a convenience-sample finding as market truth.
- **Derived over stated importance.** Customers under-report price sensitivity and over-report worthy attributes — lead on what statistically predicts the outcome.
- **Respect the margin of error and cell size.** With n per segment, small differences are noise (±1.96×√(p(1−p)/n)); don't split into cells below n≈100 without flagging.
- **Real numbers only; state the base, n and question wording.** Don't fabricate segment sizes or invent verbatim themes; quantify themes by count.
- **Correlation ≠ cause.** Driver analysis shows association; frame it as "predicts", propose tests before acting on causal claims.

## Output shape
- **Sample summary:** base · frame · response rate · weighting.
- **Segment map:** segments with size %, profile, and value; n each.
- **Driver ranking:** attributes by derived importance vs stated, with satisfaction gaps.
- **Insight synthesis:** 3-5 decision-ready "so-what" statements, each cited to a figure.
- **So-what:** the positioning/range/marketing actions and what to test next. Hand off to `insight-synthesis` / `segmentation-analysis` for depth and `dashboard-pro` / `pdf-report` for the readout.

## Worked example
> **City Mart shopper survey, n=1,450, Yangon + Mandalay, weighted to population.**
> Three segments: "convenience-first" 34% (younger, small baskets, values speed/location), "value families" 41% (price + range + freshness), "premium/health" 25% (quality/imported/health, low price sensitivity). Derived driver analysis: fresh-produce quality predicts satisfaction 2× more than price, though respondents rated price the "most important". Biggest importance-performance gap: checkout speed (high importance, low satisfaction) among convenience-first.
> **Decision:** the stated "price is king" story is misleading — fresh quality drives satisfaction hardest, so protect the fresh proposition rather than chase deeper discounts; and fix checkout speed for the convenience segment (the clearest unmet need). Confirm the fresh-quality causal link with a store-level test before reallocating range investment.

## Related
- `segmentation-analysis` — build/validate the segments quantitatively.
- `brand-health` — track the perception metrics research surfaces over time.
- `insight-synthesis` — distil multi-source findings into recommendations.
