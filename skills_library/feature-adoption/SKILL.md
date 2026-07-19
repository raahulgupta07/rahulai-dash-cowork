---
name: feature-adoption
when: on_intent
description: Measure what share of the eligible base actually uses a given feature or own-brand product attribute — an adoption rate plus an adoption curve over time — for City Holdings app features, loyalty mechanics, and Seasons product attributes. Pick it for "adoption rate", "% using X", "uptake curve", "how many took up the new feature".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks what fraction of users/customers adopt a feature, loyalty
  mechanic or product attribute, or how uptake grows over time. Needs an eligible base and a
  used-the-feature event (user/customer id, feature, first-use or usage date; optional cohort).
  Produces an adoption rate, an adoption curve, and a saturation/depth read.
---

# feature-adoption

Shipping a feature or a new own-brand attribute is not the same as it being used. Adoption measures the gap: of everyone who *could* use it, what share actually did, and how fast that share climbed. For City Holdings — a loyalty app feature, a new checkout mechanic, or a Seasons product attribute like a resealable pack — the adoption rate and its curve tell R&D and merchandising whether an investment landed or quietly stalled, before more money goes behind it.

## The method
1. **Define the eligible base and the adoption event — precisely.** Base = everyone who *could* adopt (e.g. active app users in the window, or buyers of the category). Adoption event = the first qualifying use. State both; the rate is meaningless without its denominator.
2. **Adoption rate.** `adoption % = adopters ÷ eligible_base × 100`. Report the raw counts too, not just the percent.
3. **Adoption curve.** Bucket adopters by time since launch (day/week since release) and plot **cumulative adoption % = cumulative_adopters ÷ eligible_base** — the shape shows fast-uptake vs slow-burn vs stalled.
4. **Depth, not just breadth.** Split adopters into tried-once vs repeat (e.g. ≥3 uses) so a high headline rate with no repeat use is exposed as shallow.
5. **Segment.** Adoption % by cohort/store/region/tier to find where uptake is strong vs dead, and time-to-adopt (median days from eligible to first use).

## Interpretation rules (guardrails)
- **Real events only.** Count actual usage rows; never estimate adopters. Exclude the eligible base's null/unknown ids from the denominator, don't pad it.
- **The denominator decides the story.** "% of app users" vs "% of all customers" give very different rates — state which base, and keep it stable across periods.
- **State the window and 'new'.** "New feature" = released within N weeks (state N); an adoption curve needs a fixed launch date as day 0.
- **Breadth without depth is a false win.** Always pair adoption % with repeat-use % — one-time trial is not adoption.
- **Don't annualise a young curve.** A 3-week curve can't forecast saturation; report where it is, not where you guess it lands.

## Output shape
- **Headline:** feature, period, eligible base, adopters, adoption % (with counts).
- **Curve:** cumulative adoption % by week-since-launch (table + line).
- **Depth & segments:** repeat-use %, adoption % by cohort/region/tier, median time-to-adopt.
- **So-what:** scale / iterate / retire call. Hand off to `dashboard-pro` for the live curve, or `excel-workbook` / `pdf-report` for the readout.

## Worked example
> **Loyalty app "Scan & Save" mechanic, 8 weeks post-launch, eligible base = 42,000 active app users.**
> **Adopters 11,760 → adoption 28.0%**; curve steep to week 3 (22%) then flat — a stall, not saturation. Repeat use (≥3 scans) only 34% of adopters → shallow. Adoption 41% in Yangon stores vs 12% upcountry.
> **Decision:** the flat curve + low repeat = iterate, not scale — fix the upcountry rollout and the drop-off after first scan before funding a national push; re-measure the curve in 4 weeks.

## Related
- `funnel-analysis` — the step-by-step drop-off inside the adoption event.
- `cohort-retention` — whether adopters keep using it after first use.
- `ab-test-analysis` — prove an adoption-lifting change actually caused the lift.
