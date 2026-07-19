---
name: tax-provision
when: on_intent
description: Compute City Holdings' income tax provision — taxable profit from book profit via permanent and temporary differences, current tax at the Myanmar statutory rate, and the deferred tax on timing differences. Myanmar-tax tool. Pick this when someone asks "what's our tax provision", "taxable profit", "current vs deferred tax", "temporary differences", or "deferred tax balance".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to compute the income tax provision / taxable profit / current tax /
  deferred tax / temporary vs permanent differences, for a company or the group. Needs book pre-tax
  profit, the adjustment items (non-deductibles, exemptions, capital allowances vs depreciation,
  provisions), tax losses, and the statutory rate (MMK). Produces taxable profit, current tax, deferred
  tax movement, and the closing deferred tax balance.
---

# tax-provision

The tax provision turns City Holdings' accounting profit into the tax the group actually owes, plus the
deferred tax that timing differences create. Book profit is not taxable profit: some costs are never
deductible (permanent), others are deductible in a different period than booked (temporary — e.g. tax
depreciation vs book depreciation). This skill runs that computation per company and splits the charge into
current (payable) and deferred (future).

## The method
1. **Start from book PBT.** Per company, the accounting profit before tax.
2. **Permanent differences.** Add back non-deductibles (fines, disallowed entertainment, non-deductible
   provisions); subtract exempt/incentivised income. These never reverse — they hit tax permanently.
3. **Temporary differences.** Add back book depreciation, deduct tax capital allowances; adjust provisions
   deductible only when paid, unrealised items, etc. `Taxable profit = PBT ± permanent ± temporary − tax
   losses utilised`.
4. **Current tax.** `Current tax = Taxable profit × statutory rate` (Myanmar corporate income tax rate —
   state the rate/year as an assumption).
5. **Deferred tax.** `Deferred tax balance = Σ temporary differences × rate`; the P&L deferred charge =
   change in that balance over the period. A DTL (e.g. tax depreciation ahead of book) vs a DTA (losses,
   provisions). Recognise a DTA only where future profits make it recoverable.
6. **Total charge & effective check.** `Total tax = current + deferred`; sanity-check the implied ETR
   against the statutory rate (hand to `effective-tax-rate`).

## Interpretation rules (guardrails)
- Real numbers only; state the period and the statutory rate assumed (flag as an assumption — this is a
  computation aid, not tax filing or legal advice; confirm current Myanmar rules).
- **Permanent vs temporary is the crux** — only temporary differences create deferred tax; misclassifying a
  permanent item as temporary invents a deferred balance. State each adjustment's type.
- **Deferred tax uses the enacted rate** expected when the difference reverses; state which rate.
- Only recognise a **deferred tax asset** where recovery is probable; an unrecoverable DTA is not booked.
- Currency = MMK; compute per company (tax is assessed per legal entity), then a group summary — losses in
  one company generally can't shelter profit in another.
- Never fabricate a difference, a loss, or a rate to shape the charge; show the computation transparently.

## Output shape
- A computation ladder: PBT → ± permanent → ± temporary → − losses → taxable profit → current tax.
- A deferred-tax table: temporary difference × opening/movement/closing DTA-DTL.
- KPI tiles: taxable profit, current tax, deferred tax movement, total tax charge, closing net DTA/DTL.
- For a file, hand off to `excel-workbook` (tax computation + deferred tax schedule) or `pdf-report`.

## Worked example
> **"Compute City Mart's tax provision."** Book PBT 3.0bn. Add back 0.20bn non-deductible (permanent) and
> 0.50bn book depreciation; deduct 0.65bn tax capital allowances (temporary) → taxable profit 3.05bn.
> Current tax @22% = 0.671bn. The 0.15bn net temporary difference (allowances ahead of depreciation) grows
> the DTL by 0.033bn deferred charge → total tax 0.704bn (implied ETR 23.5%, the 1.5% premium = the
> permanent add-back). **Decision:** the deferred 33m is timing and reverses as allowances slow; only the
> permanent add-back genuinely lifts the rate. Rate assumed = 22% (confirm the year's rate).

## Related
- `effective-tax-rate` — divides this total charge by PBT and reconciles it to statutory.
- `tax-reconciliation` — checks the provision against what is filed and paid.
- `pnl-consolidation` — the book pre-tax profit the computation starts from.
