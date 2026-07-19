---
name: compensation-benchmark
when: on_intent
description: Pay benchmarking for City Holdings — compare pay by role and grade against market and internal peers, measure internal equity (compa-ratio, range penetration, spread), and cost the MMK impact of proposed adjustments. Payroll-finance routine for "are we paying at market", "is our pay fair internally", and "what would a pay correction cost".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to benchmark pay by role/grade, check internal equity or pay gaps, compa-ratio
  or range penetration, market positioning (below/at/above), or the cost of a pay adjustment/increment.
  Needs current pay by role/grade + a market/reference midpoint (survey or internal band) + headcount.
  All MMK. Produces positioning vs market, an internal-equity read, and a costed adjustment scenario.
---

# compensation-benchmark

Pay that drifts below market bleeds City Holdings through attrition and overtime cover; pay that drifts above
inflates the largest controllable cost; pay that's internally inconsistent breeds disputes. This skill
positions each role/grade against a market midpoint and against internal peers, then prices what it would
cost to fix the real gaps — so pay decisions are evidence-based, not squeaky-wheel-based.

## The method
1. **Anchor to a midpoint.** For each role/grade set the market reference (survey median or the grade band
   midpoint). State the source and date — a stale or thin benchmark is a weak anchor.
2. **Compa-ratio** = actual pay ÷ midpoint. ~1.0 = at market; <0.90 = lagging (retention risk); >1.10 =
   leading (cost risk). Compute per employee, then median/spread per grade.
3. **Range penetration** = (pay − range min) ÷ (range max − range min) — where people sit in their band;
   clustering at the floor signals under-payment or slow progression.
4. **Internal equity** — within a grade, compare pay spread and check that higher grades don't overlap
   downward into lower ones (grade compression); flag same-role pay gaps not explained by tenure/performance.
5. **Cost the adjustment** — for a proposed correction (bring lagging staff to ≥0.95 compa-ratio, or an
   X% increment), sum the incremental MMK: per-head uplift × heads, plus statutory/benefit on-costs. Show
   annualised cost and the labour-to-revenue impact.
6. **Prioritise** — fix retention-critical, market-lagging, high-attrition roles first; not an across-the-board raise.

## Interpretation rules (guardrails)
- Real numbers only; never invent a market rate or headcount. State the benchmark source and as-of date.
- **Compare like roles** — same job family/grade/region; a raw average pay gap across mixed roles is meaningless.
- Cost adjustments **fully loaded** (base + statutory + benefits on-cost); don't quote a base-only uplift as the cost.
- Distinguish a market gap (external) from an equity gap (internal) — they need different fixes.
- **PII care (strict on comp data):** report by role/grade in aggregate; **suppress any group with fewer than 5
  employees**, never show or imply an individual's salary, and mask small cells rather than round them.
- Currency = MMK; a benchmark in another currency must be converted at a stated rate and dated.

## Output shape
- Positioning table: role/grade → market midpoint → median actual → compa-ratio → below/at/above (with N per group).
- Internal-equity read: range penetration, within-grade spread, compression flags.
- A costed adjustment scenario: incremental MMK (fully loaded), annualised, and labour-to-revenue impact.
- KPI tiles: median compa-ratio, % of staff below 0.90, cost-to-market MMK, adjusted labour-to-revenue %.
  For a file, hand off to `excel-workbook` or `pdf-report`.

## Worked example
> **"Are our store supervisors paid at market, and what to fix it?"** 140 supervisors (Grade 4), median pay
> 0.86 compa-ratio — 22% sit below 0.90, clustered at range floor; this grade's attrition is the group's
> highest and drives the F&B overtime seen in `labour-cost-planning`. No internal compression. Bringing the
> lagging 22% to 0.95 costs 0.18bn MMK/yr fully loaded (+0.1pt labour-to-revenue) — far below the overtime +
> re-hiring it should stem. **Decision:** targeted correction for Grade 4 supervisors only, not a blanket
> rise. Cost feeds `labour-cost-planning`; attrition context from `headcount-attrition`.

## Related
- `labour-cost-planning` — where the costed adjustment lands in the labour plan and ratios.
- `headcount-attrition` — the turnover signal that flags which pay gaps are retention-critical.
- `what-if-scenario` — flex increment %, coverage and thresholds to test adjustment cost.
