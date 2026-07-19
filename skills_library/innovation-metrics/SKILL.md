---
name: innovation-metrics
when: on_intent
description: Measure how much of City Holdings' revenue comes from recently launched own-brand/Seasons products — the innovation vitality index (% revenue from new products) plus margin and count of new lines. Pick it for "vitality index", "% revenue from new products", "how innovative", "new product revenue share".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks what share of revenue comes from new/recent products, for a
  vitality/innovation index, or how the innovation engine is contributing. Needs product sales
  with a launch date (product, revenue MMK, launch date, period; optional margin, target).
  Produces a vitality index, new-vs-core split, and an innovation-contribution read.
---

# innovation-metrics

A portfolio that lives on the same old own-brand lines is quietly ageing. Innovation metrics quantify the renewal: how much of this period's revenue is carried by products launched recently — the **vitality index** — plus how many new lines there are and what margin they bring. For City Holdings and its Seasons NPD engine, the vitality index is the single number that says whether R&D investment is actually showing up in the top line, not just in the pipeline.

## The method
1. **Define 'new' — and freeze it.** New = launched within N months (commonly 24–36; state N). Tag each product new vs core by launch date. The whole index hinges on this cut-off, so state it every time.
2. **Vitality index.** **new-product vitality % = new-product revenue ÷ total revenue × 100** for the period — the headline innovation-contribution number.
3. **Count and margin of new.** Number of new products contributing, and **new-product margin % = (new revenue − new cost) ÷ new revenue × 100** vs core margin — new lines that dilute margin aren't a clean win.
4. **Trend the index.** Vitality % across periods — a rising index = a working innovation engine; a falling one = launches not replacing ageing revenue.
5. **Quality of contribution.** Concentration (is vitality carried by one lucky launch or a broad set?) and vitality vs any innovation target the org sets.

## Interpretation rules (guardrails)
- **Real revenue with real launch dates only, in MMK.** No launch date = can't classify new vs core; report coverage, don't assume "core".
- **State N every time.** "% revenue from new products" is undefined without the new-window; a 12-month vs 36-month cut-off give very different indices.
- **Vitality with margin, not alone.** High vitality on dilutive margin can destroy value — always pair the index with new-product margin.
- **One hit ≠ a healthy engine.** If a single launch drives the whole index, say so — breadth of contribution matters.
- **Don't compare indices across different N.** Keep the new-window constant when trending or benchmarking.

## Output shape
- **Headline:** period, new-window N, **vitality index %** (with new and total revenue in MMK).
- **New vs core:** revenue, margin %, count for new vs core; vitality trend across periods.
- **Contribution quality:** top contributing launches + concentration note; vs target if set.
- **So-what:** is the innovation engine renewing revenue? Hand off to `dashboard-pro`, or `excel-workbook` / `pdf-report` for the innovation review.

## Worked example
> **City Holdings own-brand portfolio, FY, new = launched within 24 months.**
> Total revenue MMK 8,400,000,000; new-product revenue MMK 1,092,000,000 → **vitality index 13.0%** (up from 9% last year). 14 new lines; new-product margin 34% vs core 37% — slightly dilutive. Contribution broad — top launch (*Seasons Roasted Cashew*) is only 19% of new revenue.
> **Decision:** the engine is renewing (index rising, broad contribution) but new lines run thinner margin — hold the launch cadence via `new-product-pipeline` while tightening new-line costing through `product-profitability` to lift the margin gap.

## Related
- `new-product-pipeline` — the funnel that feeds the launches this measures.
- `product-performance` — per-product revenue/target detail behind the new-vs-core split.
- `roadmap-prioritization` — steer innovation spend toward higher-value initiatives.
