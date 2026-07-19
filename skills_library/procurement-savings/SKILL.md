---
name: procurement-savings
when: on_intent
description: Track City Holdings' procurement savings — negotiated vs realised, price variance vs baseline, and the savings pipeline by stage — so claimed savings actually reach the P&L. Pick this for "how much did we save", "negotiated vs realised savings", "price variance", or "savings pipeline status".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks how much procurement saved, whether negotiated savings were realised,
  about price variance vs a baseline/last price, or the status of savings initiatives. Needs baseline
  prices, negotiated/new prices, actual purchase volumes and prices, and (if available) initiative
  stage. Produces negotiated vs realised savings, price-variance MMK, and a pipeline by stage.
---

# procurement-savings

Procurement teams announce big negotiated savings; the CFO only cares what actually landed in the P&L.
The gap between the two — a rate negotiated but never applied, or volumes that shifted away — is where
"savings" evaporate. This skill reconciles negotiated to realised savings and tracks the pipeline so
City Holdings' savings are verified against real purchases, not slideware.

## The method
1. **Set the baseline** per item/supplier: prior contract price, last-paid price, or a market index —
   state which. Savings are meaningless without a defined baseline.
2. **Negotiated (potential) savings** = (baseline price − new price) × expected annual volume.
3. **Realised savings** = Σ over actual purchases of (baseline price − actual price paid) × actual qty,
   in the period. This is what the P&L sees.
4. **Reconcile negotiated → realised.** Explain the gap: lower volume than expected, off-contract buying
   at old prices (maverick spend), phasing/timing, or price creep back up.
5. **Price variance** = (actual price − baseline) × actual qty per item — negative = saving, positive =
   cost increase (inflation/leakage) to flag.
6. **Pipeline:** roll up initiatives by stage (identified / negotiating / contracted / realised) with
   MMK at each, so forecast savings are stage-weighted, not double-counted.

## Interpretation rules (guardrails)
- Real numbers only; **MMK**; state the period and the baseline definition.
- **Realised is the truth; negotiated is a forecast** — never report negotiated as achieved savings.
- A realised < negotiated gap is a **FINDING to explain** (volume, maverick spend, timing), not a
  failure verdict — attribute it.
- **Don't double-count** the same saving across companies or across pipeline stages; move it forward, not
  add it twice.
- Cost *increases* (positive price variance) are real and must be shown, not hidden to flatter net
  savings — report gross savings, gross increases, and net.
- Guard against a shrinking baseline making trivial "savings"; use a stable, stated reference.

## Output shape
- **KPIs:** negotiated savings MMK, realised savings MMK, realisation rate %, price variance MMK, net
  savings MMK.
- **Bridge:** negotiated → realised with gap reasons (volume / maverick / timing / creep).
- **Pipeline:** initiatives by stage with weighted MMK.
- **Findings:** initiatives leaking (contracted but unrealised) + categories with positive price variance.
- Hand off to `excel-workbook` (savings tracker) / `dashboard-pro` / `spend-analysis`.

## Worked example
> **"Did we realise the packaging savings we negotiated?"** Negotiated 240M MMK (9% off corrugated
> across the group); realised only **150M MMK** — a 90M gap because City F&B kept buying 18% of volume
> off-contract at the old price (maverick spend) and the deal started 2 months late. Price variance was
> −150M (saving) net of a +22M creep on tape. **Finding + action:** enforce the contract for City F&B
> to recover the 90M run-rate (→ `spend-analysis` for the off-contract lines); move the initiative to
> "realised" only for the applied volume.

## Related
- `spend-analysis` — the spend baseline and off-contract leakage behind the gap.
- `vendor-payment-terms` — discount capture as another realised-savings stream.
- `margin-bridge` — how realised procurement savings show up in the cost effect.
