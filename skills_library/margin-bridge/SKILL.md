---
name: margin-bridge
when: on_intent
description: Explain why City Holdings' gross margin moved between two periods by decomposing the change into price, volume, mix and cost effects as a waterfall. Pick this when someone asks "why did margin drop", "what drove the margin change", or "bridge this quarter's margin vs last".
version: 1
scope: org
category: Analytics
when_to_use: >
  ON INTENT when the user asks WHY gross margin / gross profit changed between two periods and wants
  it attributed to price / volume / mix / cost. Needs per-product-or-category rows for BOTH periods
  with units (volume), revenue (→ price), and COGS (→ unit cost). Produces a bridge/waterfall from
  the base-period margin to the current-period margin with each effect quantified in MMK and pts.
---

# margin-bridge

"Gross margin fell from 24% to 22%" is a symptom; the group needs the cause. A margin bridge splits
that 2-point drop into named, additive effects — did City Mart discount (price), sell more low-margin
staples (mix), sell more overall (volume), or did Pahtama's supplier costs rise (cost)? Each effect is
actionable by a different owner, so the decomposition IS the decision.

## The method
1. **Pull both periods at the same grain** (product or category × company). For each row get units,
   revenue, COGS in the base period (0) and current period (1); derive price = revenue/units and unit
   cost = COGS/units.
2. **Compute the standard effects** (hold others at base, additive so they sum to the total change):
   - **Volume**: Σ (units₁ − units₀) × base unit margin — same mix, more/less quantity.
   - **Price**: Σ units₁ × (price₁ − price₀) — realised selling-price change.
   - **Cost**: Σ units₁ × −(cost₁ − cost₀) — input/supplier cost change (rising cost = negative).
   - **Mix**: the residual — shift of volume toward higher/lower-margin lines, holding total volume.
3. **Reconcile.** Volume + Price + Mix + Cost must equal the actual gross-profit change; carry any
   rounding as a small explicit residual, never hide it.
4. **Express in both units:** MMK of gross profit AND margin points, so "price cost us 1.1 pts / 3.2bn".
5. **New/dropped SKUs**: products present in only one period can't have a price/cost effect — bucket
   them as entry/exit volume, don't let them distort price.

## Interpretation rules (guardrails)
- Real numbers only from the query steps; the four effects must **reconcile to the actual change** —
  show the tie-out.
- **Mix is the residual, computed last** — don't estimate it independently or it won't add up.
- **Weight by revenue/volume, never simple-average** product margins to a group number.
- Require a **minimum unit base** per line (e.g. n ≥ 30 transactions) before trusting a per-unit price;
  thin lines go into an "other" bucket.
- Get the **cost sign right**: a rising unit cost is an unfavourable (negative) contribution to margin.
- State the two periods, the grain, and that currency = MMK.

## Output shape
- A waterfall: Base margin → +/− Volume → +/− Price → +/− Mix → +/− Cost → Current margin, each bar
  labelled in MMK and margin points, with the reconciliation residual shown.
- A one-line narrative naming the dominant effect and its owner (buying / pricing / category / ops).
- For a file, hand off to `excel-workbook` (bridge model + waterfall chart) or `pdf-report`/`docx-report`.

## Worked example
> **"Why did retail gross margin fall from 24.0% to 22.1% H1 vs H2?"** Bridge on 24.4bn MMK gross
> profit change: Cost −2.9bn (Pahtama-supplied FMCG input prices up ~4%, the biggest driver, −1.4 pts),
> Mix −1.1bn (shoppers shifted to lower-margin staples/rice, −0.6 pts), Price +0.8bn (fewer promos,
> +0.4 pts favourable), Volume +0.4bn. Effects tie to the −2.9bn actual. **Decision:** margin loss is a
> buying/cost problem, not pricing — take it to `cogs-analysis` for supplier action, not a price cut.

## Related
- `cogs-analysis` — chase the cost effect down to supplier/category.
- `pnl-consolidation` — the P&L whose margin line this bridge explains.
- `impact-quantification` / `excel-workbook` — size and deliver the effects.
