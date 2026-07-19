---
name: legal-spend
when: on_intent
description: Analyse City Holdings' external legal spend — by matter, law firm, entity and category — against budget, and surface overspend, rate creep and the matters driving cost. Pick this for "our legal spend", "external counsel costs", "are we over legal budget", or "which matters cost the most".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about external legal/counsel spend, law-firm costs, legal budget variance,
  or cost by matter. Needs legal invoices/spend data (matter, firm, entity, category, amount, date, hours,
  rate) and a budget. Produces a spend breakdown vs budget with variance and cost-driver analysis — a
  spend-analytics read, NOT legal advice or a judgement on any matter's merits.
---

# legal-spend

External counsel is one of the harder line items to control: bills arrive per matter, per firm, per
partner rate, and the total only becomes visible at year-end when it's already spent. This skill breaks
City Holdings' legal spend down by matter, firm and entity, lines it against budget, and surfaces where
the money actually went — so "legal cost a lot this year" becomes "4.1bn MMK, 22% over budget, one
litigation matter is 40% of it, and blended rates rose 15%".

## The method
1. **Structure the spend** — allocate each invoice to matter, law firm, entity, and category (litigation,
   advisory, M&A, compliance, IP, employment). Normalise to **MMK**; state any FX rate/date for foreign bills.
2. **Budget variance** — actual vs budget by category/entity → variance (MMK and %); flag material overspend
   (default >10% and above a MMK floor so trivial % on small budgets don't dominate).
3. **Cost drivers** — rank matters and firms by spend; apply a Pareto read (which few matters/firms are
   ~80% of spend). Concentration is a management signal, not a fault.
4. **Rate & efficiency read** — where hours/rates exist, blended rate per firm and its trend; flag **rate
   creep** (blended rate up materially YoY) and matters with high spend but no resolution progress.
5. **Fixed vs hourly / panel adherence** — where captured, share of spend on panel vs off-panel firms and
   fixed-fee vs hourly; off-panel or all-hourly concentration is a cost-control flag.

## Interpretation rules (guardrails)
- Real invoices, amounts and rates only; **never fabricate a spend figure, a rate, or a budget**. Missing
  budget = "no budget to compare", not an assumed one.
- **State the period, currency (MMK), and population** (entities/firms covered, any exclusions like
  disbursements or tax).
- **Spend is not merit.** A matter costing a lot isn't a finding about whether it should be run — that's
  legal's call. This is **cost analytics, NOT legal advice**; report the money, not the legal strategy.
- Keep matter-level spend **confidential** (it can reveal litigation posture) — aggregate for wider
  audiences; matter detail only to the requester's scope.
- Rank by MMK impact, not row count; one 1.6bn MMK litigation matter outweighs 100 small advisory bills —
  but note recurring small off-panel spend as a separate control signal.

## Output shape
- **Spend breakdown:** by matter / firm / entity / category → MMK, share of total.
- **Budget variance:** actual vs budget by category/entity → MMK and % variance; the material overspends.
- **Cost drivers:** top matters/firms (Pareto), blended-rate trend, panel vs off-panel split.
- **So-what:** where to intervene — the runaway matter, the rate creep, the off-panel leakage.
- Hand off to `pdf-report` (legal-ops cost memo) / `excel-workbook` / `dashboard-pro`.

## Worked example
> **"How's our legal spend tracking vs budget?"** YTD external spend **4.1bn MMK vs 3.4bn budget (+22%,
> HIGH overspend)**. Drivers: one **supplier-breach litigation matter = 1.6bn MMK (40% of spend)**, single
> firm; blended rate on that firm **up 15% YoY** (rate creep). 18% of spend is **off-panel** advisory
> scattered across small bills. **Finding + action:** review the litigation matter's staffing/rate with the
> firm and consider a fixed-fee cap; tighten panel adherence to pull the off-panel 18% back on-panel.
> Cost-analytics read — the decision to run the matter stays with legal; this is about the cost, not the case.

## Related
- `litigation-tracking` — the matters that drive much of this spend.
- `spend-analysis` / `vendor-payment-terms` — the broader procurement-spend siblings.
- `budget-vs-actual` — the general budget-variance engine this mirrors for legal cost.
