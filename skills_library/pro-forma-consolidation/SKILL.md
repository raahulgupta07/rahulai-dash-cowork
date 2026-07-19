---
name: pro-forma-consolidation
when: on_intent
description: Pro-forma consolidation for an M&A deal — combine acquirer and target statements, run purchase price allocation (asset step-up, goodwill), layer in acquisition debt and new shares, and produce combined pro-forma income statement and balance sheet. Produces the merged financials the accretion/LBO models build on.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "combine the two companies / pro-forma balance sheet / how much
  goodwill / purchase price allocation / consolidated statements after the deal / where does the
  premium go on the balance sheet". Needs both companies' statements, offer price, consideration mix,
  step-up assumptions, and financing terms. Produces the combined IS + BS with PPA, goodwill, and
  new capital structure.
---

# pro-forma-consolidation

Build the combined company's financials the day after close. You add the two firms' line items, but the acquisition itself rewrites the balance sheet: the purchase price is allocated to the target's assets (often stepped up to fair value), the excess over net identifiable assets becomes goodwill, target equity is wiped and replaced by the new consideration, and acquisition debt and any newly issued shares land on the combined books. This consolidated set is the foundation `accretion-dilution` and `lbo-model` sit on.

## The method

1. **Purchase price (equity):** `purchase equity = offer price × target shares`. Add assumed net debt for the total consideration where relevant.
2. **Net identifiable assets acquired:** target book equity, then step selected assets to fair value: `write-up = fair value − book value` (PP&E, intangibles like customer lists/brand). `stepped net assets = book equity + Σ write-ups − new deferred tax liability`, where `DTL = write-up × tax` (tax basis usually unchanged → a DTL).
3. **Goodwill:** `goodwill = purchase equity − stepped net identifiable assets`. This is the plug — the premium over fair value of net assets.
4. **Sources & uses:** uses = purchase equity + fees; sources = new debt + cash on hand + new equity issued. They must balance.
5. **Combined balance sheet:** add line items, then adjust — eliminate target's old equity, add goodwill + asset write-ups + DTL, subtract cash used, add new debt, add new share capital, expense/ capitalize fees.
6. **Combined income statement:** `PF revenue/EBITDA = acquirer + target (± synergies)`; then subtract **incremental D&A from the step-up** (`write-up / useful life`) and **new interest** (`new debt × Kd`); tax the result. Intangible amortization and step-up depreciation are the recurring PPA drag on PF earnings.
7. **Check:** balance sheet balances (`assets = liabilities + equity`); goodwill ≥ 0 (negative → bargain purchase, booked as a gain — flag it).

## Interpretation rules (guardrails)

- **Goodwill is a plug, not an input** — it falls out of purchase price minus stepped net assets; never hard-code it.
- **Step-ups create a DTL and recurring D&A** — both must flow (DTL to the BS, incremental D&A to the IS). Omitting them overstates PF earnings.
- **Eliminate the target's old equity** — you don't add the acquirer's and target's equity together; target equity is replaced by consideration.
- **Sources = Uses, and Assets = Liabilities + Equity** — the twin balancing identities; if either breaks, the model is wrong (hand to `methodology-checker`).
- **Real numbers, one currency, one as-of date.** State fair-value and useful-life assumptions; cite the source of each.

## Output shape

- Hand off to `excel-workbook` — sources & uses, the PPA/goodwill bridge, and the combined IS + BS.
- Hand off to `pdf-report` — the pro-forma financials exhibit in the deal memo.

## Worked example

> **Target:** book equity 400, purchase equity 1,800 → premium over book 1,400. Step up PP&E by 200 (10-yr life) and intangibles by 300 (15-yr life); tax 25%.
> DTL = (200+300)×0.25 = **125**. Stepped net identifiable assets = 400 + 500 − 125 = **775**.
> Goodwill = 1,800 − 775 = **1,025**.
> Incremental D&A = 200/10 + 300/15 = 20 + 20 = **40/yr** → after-tax hit 40×0.75 = 30 to PF net income. Fund with 1,000 new debt at 6% → new interest 60 (after-tax 45). Combined balance sheet: +1,025 goodwill, +500 write-ups, +125 DTL, +1,000 debt, target's old 400 equity eliminated and replaced by the consideration — assets = liabilities + equity holds.

## Related

- `accretion-dilution` (skill) — uses the PF income statement (incl. step-up D&A) for PF EPS.
- `lbo-model` (skill) — same sources & uses and opening balance sheet, financial-sponsor lens.
- `methodology-checker` (skill) — verifies the balance sheet balances and goodwill ≥ 0.
